// The host serves static files. Only this visitor's worker runs Python.
import {loadPyodide} from "../../pyodide-314.0.8/pyodide.mjs";

const blockSize = 128;
let pythonReady;
function tester() {
  if (!pythonReady) pythonReady = (async () => {
    const runtime = new URL("../../pyodide-314.0.8/", import.meta.url);
    const py = await loadPyodide({indexURL: runtime.href});
    // Only these repository modules are installed in the worker's Python filesystem.
    const files = ["browser_runner", "infTester", "additive_decompose", "additive_sections", "infon_ghosts",
                   "infon_model", "multiplicative_decompose", "prefix_sections"];
    await Promise.all(files.map(async name => {
      const response = await fetch(new URL("../" + name + ".py", import.meta.url));
      if (!response.ok) throw new Error("Could not load " + name + ".py (" + response.status + ").");
      py.FS.writeFile(name + ".py", await response.text());
    }));
    return py.pyimport("browser_runner");
  })().catch(error => { pythonReady = null; throw error; });
  return pythonReady;
}

// Cases are sequential and grouped by parent. Keep only filter bits in the index.
// The original JSON lines stay in immutable blocks shared with the export Blob.
const filters = {
  all: () => true,
  correct: r => r.left.status === "correct" && r.right.status === "correct",
  incorrect: r => r.left.status === "incorrect" || r.right.status === "incorrect",
  invalid: r => r.left.status === "invalid" || r.right.status === "invalid",
  ghosts: r => r.left.ghost_moves_needed.length + r.right.ghost_moves_needed.length > 0,
  sum_mismatch: r => r.sum_check?.status === "incorrect",
  sum_impossible: r => r.sum_diagnosis === "impossible",
  result_mismatch: r => r.result_check?.status === "incorrect",
  reconstruction_mismatch: r => r.reconstruction?.frame_matches === false || r.reconstruction?.cycles_match === false
};
const filterNames = Object.keys(filters);
const checks = Object.values(filters);
let groups = new Map(), blocks = [], state = {status: "idle"};
let iterator, nextBlock, restorePromise, saving;

function indexCase(row) {
  const name = row.parent.infon;
  if (!groups.has(name)) groups.set(name, {first: state.count, flags: []});
  let flags = 0;
  for (let i = 0; i < checks.length; i++) if (checks[i](row)) flags |= 1 << i;
  groups.get(name).flags.push(flags);
  state.count++;
}

function exportUrl() {
  return URL.createObjectURL(new Blob(blocks, {type: "application/x-ndjson"}));
}

// Keep one completed inspector run for refresh. Live runs and comparison windows
// have independent workers. Private browsing or a full quota can still use Export.
async function snapshot(save) {
  if (!self.indexedDB) return;
  const db = await new Promise((resolve, reject) => {
    const open = indexedDB.open("proteus-infon-explorer-v1", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("runs");
    open.onsuccess = () => resolve(open.result);
    open.onerror = () => reject(open.error);
  });
  try {
    await new Promise((resolve, reject) => {
      const tx = db.transaction("runs", save ? "readwrite" : "readonly");
      const store = tx.objectStore("runs");
      if (save) store.put(save, "latest");
      else {
        const read = store.get("latest");
        read.onsuccess = () => {
          if (!read.result || state.status !== "idle") return;
          ({state, groups, blocks} = read.result);
          state.export_url = exportUrl();
        };
      }
      tx.oncomplete = resolve;
      tx.onabort = tx.onerror = () => reject(tx.error);
    });
  } finally { db.close(); }
}

function advance() {
  if (!iterator) return;
  try {
    const lines = iterator.next_lines(blockSize);
    if (!lines) throw new Error("The tester ended without a summary.");
    blocks.push(new Blob([lines, "\n"]));
    for (const line of lines.split("\n")) {
      const row = JSON.parse(line);
      if (row.type === "summary") {
        if (row.total_tests !== state.count) throw new Error("Case count disagrees with the summary.");
        state.summary = row;
        state.status = "complete";
        state.export_url = exportUrl();
        iterator.destroy();
        iterator = null;
        saving = snapshot({state: {...state, export_url: null}, groups, blocks}).catch(() => {});
        return;
      }
      indexCase(row);
    }
    // Yield between blocks so status and stop requests stay responsive.
    nextBlock = setTimeout(advance, 0);
  } catch (error) {
    state.status = "error";
    state.error = error.message;
    iterator?.destroy();
    iterator = null;
  }
}

async function handle(path, params, body) {
  if (path === "/api/section-options") {
    const catalog = JSON.parse((await tester()).catalog_json());
    catalog.comparison_url = new URL("../../../explorer-compare.html", import.meta.url).href;
    return catalog;
  }
  if (path === "/api/preset-summary") {
    const {operation, preset, start, end, ghosts} = body;
    const trial = (await tester()).BrowserRun(JSON.stringify({operation, start, end, ghosts, section_options: {preset}}));
    try { return JSON.parse(trial.summary_json()); }
    finally { trial.destroy(); }
  }
  if (path === "/api/status") {
    restorePromise ??= snapshot().catch(() => {});
    await restorePromise;
    await saving;
    return state;
  }
  if (path === "/api/run") {
    const python = await tester();
    if (iterator) throw new Error("A run is already in progress.");
    iterator = python.BrowserRun(JSON.stringify(body));
    if (state.export_url) URL.revokeObjectURL(state.export_url);
    const {operation, start, end, ghosts} = body;
    state = {id: crypto.randomUUID(), operation, start, end, ghosts, status: "running", count: 0,
             section_options: JSON.parse(iterator.options_json), summary: null};
    groups = new Map();
    blocks = [];
    nextBlock = setTimeout(advance, 0);
    return state;
  }
  if ((params.run ?? body?.id) !== state.id) throw new Error("This run was replaced.");
  if (path === "/api/cancel") {
    if (iterator) {
      clearTimeout(nextBlock);
      iterator.destroy();
      iterator = null;
      state.status = "cancelled";
    }
    return state;
  }
  const filter = filterNames.indexOf(params.filter ?? "all");
  if (filter < 0) throw new Error("Unknown case filter.");
  const bit = 1 << filter;
  if (path === "/api/parents") {
    const parents = [];
    for (const [infon, group] of groups) {
      if (!infon.includes(params.q ?? "")) continue;
      const count = filter === 0 ? group.flags.length : group.flags.reduce((n, flags) => n + Boolean(flags & bit), 0);
      if (count) parents.push({infon, count});
    }
    const offset = params.offset ?? 0;
    return {parents: parents.slice(offset, offset + 40), total: parents.length};
  }
  if (path === "/api/case") {
    const group = groups.get(params.parent);
    let offset = params.offset ?? 0;
    for (let i = 0; group && i < group.flags.length; i++) {
      if (group.flags[i] & bit && offset-- === 0) {
        const index = group.first + i;
        const lines = await blocks[Math.floor(index / blockSize)].text();
        return JSON.parse(lines.split("\n")[index % blockSize]);
      }
    }
    throw new Error("No matching case.");
  }
  throw new Error("Unknown tester action.");
}

self.onmessage = async ({data: {id, path, params, body}}) => {
  try { self.postMessage({id, result: await handle(path, params, body)}); }
  catch (error) { self.postMessage({id, error: error.message}); }
};
