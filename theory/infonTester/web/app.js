const $ = id => document.getElementById(id);
const number = value => value.toLocaleString();
const sides = ["left", "right"];
let sectionCatalog;
const capitalize = word => word[0].toUpperCase() + word.slice(1);
let run = null;
let runCaseCount;
let parent = null;
let caseIndex = 0;
let parentOffset = 0;
let parentRequest = 0;
let caseRequest = 0;
let shownCase = null;
let selectedSinglet = null;
let pollTimer;
let searchTimer;
const browserTester = document.documentElement.hasAttribute("data-browser-runner")
  ? await import("./browser-client.js") : null;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function api(path, params = {}, body) {
  if (browserTester) return browserTester.request(path, params, body);
  const url = new URL(path, location.origin);
  url.search = new URLSearchParams(params);
  const options = body === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)
  };
  const response = await fetch(url, options);
  const result = await response.json();
  if (!response.ok) throw Error(result.error || response.statusText);
  return result;
}

function showError(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

function buildRuleControls() {
  const choices = {
    trigger: {always: "Always", invalid: "Only if child is invalid", never: "Never"},
    strategy: {"parent-projection": "Project parent links", "wrap-count": "Count frame wraps",
               "parent-frame-crossings": "Count parent-frame crossings", "crossing-reassignment": "Reassign full-turn crossing"}
  };
  for (const side of sides) {
    for (const [key, items] of Object.entries(choices)) {
      const label = element("label", capitalize(side) + " " + key);
      const select = element("select");
      select.id = side + "-" + key;
      for (const [value, title] of Object.entries(items)) select.add(new Option(title, value));
      label.append(select);
      $(side + "-rules").append(label);
    }
  }
}

function selectedRules() {
  return {closure: $("closure").value,
          trigger: sides.map(side => $(side + "-trigger").value),
          strategy: sides.map(side => $(side + "-strategy").value)};
}

function presetsFor(operation) {
  return operation === "additivePrefixDecompose" ? sectionCatalog.shared_first_presets : sectionCatalog.presets;
}

function buildPresetMenu(operation) {
  const select = $("preset");
  select.replaceChildren();
  const shared = operation === "additivePrefixDecompose";
  const groups = new Map();
  for (const [name, rule] of Object.entries(presetsFor(operation))) {
    // An open explorer can still serve an older catalog alongside this page.
    if (rule.on_wrong_sum) continue;
    const closure = rule.closure === "section" ? "Section" : "First return";
    let container = select;
    let label = closure + " · reassign both";
    if (shared) {
      const left = rule.strategy[0] === "parent-projection" ? "project left" : "count left crossings";
      const right = rule.strategy[1] === "wrap-count" ? "count right wraps" : "count right crossings";
      label = closure + " · " + left + ", " + right;
      if (rule.trigger[1] === "invalid") label += " if invalid";
      if (name === "mixed") label += " (original mixed)";
      if (!groups.has(closure)) {
        const group = document.createElement("optgroup");
        group.label = rule.closure === "section" ? "Section traversal" : "First return in parent cycles";
        groups.set(closure, group);
        select.append(group);
      }
      container = groups.get(closure);
    }
    const option = new Option(label, name);
    if (name === "crossing-reassignment") {
      option.text += " (1–24)";
      option.dataset.start = "1";
      option.dataset.end = "24";
    }
    container.append(option);
  }
  const custom = new Option("Custom", "custom");
  custom.disabled = true;
  custom.hidden = true;
  select.add(custom);
}

function updateRuleControls() {
  const options = selectedRules();
  const same = rule => rule.closure === options.closure && sides.every((side, i) =>
    rule.trigger[i] === options.trigger[i] && rule.strategy[i] === options.strategy[i]);
  const presets = presetsFor($("operation").value);
  const preset = Array.from($("preset").options).find(option => {
    const reference = option.dataset;
    const matchesRange = !reference.start || ($("start").value === reference.start && $("end").value === reference.end);
    return matchesRange && $("ghosts").checked && presets[option.value] && same(presets[option.value]);
  });
  $("preset").value = preset?.value ?? "custom";
  for (const side of sides) {
    $(side + "-strategy").disabled = $(side + "-trigger").disabled || $(side + "-trigger").value === "never";
  }
}

function showRules(operation, options) {
  $("section-options").hidden = !sectionCatalog.operations[operation];
  if ($("section-options").hidden) return;
  buildPresetMenu(operation);
  for (const side of sides) {
    $(side + "-strategy").querySelector('option[value="crossing-reassignment"]').hidden = operation === "additivePrefixDecompose";
  }
  $("closure").value = options.closure;
  for (const [i, side] of sides.entries()) {
    // A child previously triggered only by a retry has no initial ghost action.
    $(side + "-trigger").value = options.trigger[i] === "wrong-sum" ? "never" : options.trigger[i];
    $(side + "-strategy").value = options.strategy[i];
  }
  updateRuleControls();
}

function applyPreset(operation, name) {
  $("ghosts").checked = true;
  if (name === "crossing-reassignment") {
    $("start").value = "1";
    $("end").value = "24";
  }
  showRules(operation, presetsFor(operation)[name]);
}

// This predicts the number of splits only. Every child and verdict still comes from Python.
// Return a lower bound for enormous runs so live edits always give a prompt answer.
const previewLimit = 100_000_000;
function caseCount(operation, start, end) {
  if (end > previewLimit) return Infinity;
  let total = 0;
  for (let size = start; size <= end; size++) {
    if (operation === "multiplicativeDecompose") {
      for (let factor = 1; factor * factor <= size; factor++) {
        if (size % factor === 0) total += size * (factor * factor === size ? 1 : 2);
      }
    } else {
      // Every parent value has one case per cut along its traversal.
      total += size * (operation === "additivePrefixDecompose" ? size : size - 1);
    }
    if (total > previewLimit) return Infinity;
  }
  return total;
}

function updatePreview() {
  const start = $("start").valueAsNumber, end = $("end").valueAsNumber;
  const preview = $("case-preview");
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start < 1 || end < start) {
    preview.textContent = "";
    return;
  }
  const operation = $("operation").value;
  const count = caseCount(operation, start, end);
  const amount = Number.isFinite(count) ? number(count) : "over " + number(previewLimit);
  preview.textContent = "Selected run · " + amount + (count === 1 ? " case" : " cases");
}

function empty(title, message) {
  $("case").hidden = true;
  $("empty").hidden = false;
  $("empty").replaceChildren(element("h3", title), element("p", message));
}

function summaryTable(summary, label) {
  const table = element("table");
  table.append(element("caption", label));
  const headings = element("tr");
  for (const title of ["Measure", "Left", "Right"]) headings.append(element("th", title));
  table.append(headings);
  const fields = {
    correct: "Correct", incorrect: "Incorrect", invalid: "Invalid",
    tests_needing_ghosts: "Cases needing ghosts", ghost_operations_needed: "Ghost moves needed",
    ghost_operations_applied: "Ghost moves applied"
  };
  for (const [key, label] of Object.entries(fields)) {
    const row = element("tr");
    row.append(element("th", label), ...sides.map(side => element("td", number(summary[side][key]))));
    table.append(row);
  }
  return table;
}

function renderStatsRow(prefix, summary, count) {
  const cell = name => $(prefix + name);
  cell("total").textContent = number(count);
  const exact = summary?.exact_reconstructions;
  cell("reconstruction-summary").hidden = exact == null;
  if (exact != null) {
    cell("exact-reconstructions").textContent = number(exact);
    cell("reconstruction-mismatches").textContent = number(count - exact);
  }
  const representable = summary?.representable_reconstructions;
  const subtotal = cell("representable-reconstructions");
  subtotal.hidden = !representable;
  if (representable) {
    subtotal.textContent = "Representable cuts · " + number(representable.exact) + " / " + number(representable.total) + " exact";
  }
  const checks = summary?.result_checks ?? summary?.sum_checks;
  cell("sum-summary").hidden = !checks;
  if (checks) {
    cell("check-label").textContent = summary.result_checks ? "Correct results" : "Correct sums";
    cell("correct-sums").textContent = number(checks.correct);
    cell("sum-other").textContent = "Incorrect " + number(checks.incorrect) + " · Unreadable " + number(checks.invalid);
  }
  for (const side of sides) {
    const stats = summary?.[side];
    cell(side + "-correct").textContent = stats ? number(stats.correct) : "—";
    cell(side + "-other").textContent = "Incorrect " + (stats ? number(stats.incorrect) : "—") +
                                    " · Invalid " + (stats ? number(stats.invalid) : "—");
  }
  cell("ghost-cases").textContent = summary?.tests_needing_ghosts != null ? number(summary.tests_needing_ghosts) : "—";
  cell("moves").textContent = summary ? number(summary.left.ghost_operations_needed + summary.right.ghost_operations_needed) : "—";
}

function updateOverview() {
  const busy = ["running", "stopping"].includes(run.status);
  const summary = run.summary;
  const states = {running: "Running", stopping: "Stopping", complete: "Complete",
                  error: "Failed", cancelled: "Stopped"};
  $("status").dataset.state = run.status;
  const progress = number(run.count) + (Number.isFinite(runCaseCount) ? " of " + number(runCaseCount) : "") + " cases";
  $("status").textContent = busy || run.status === "cancelled" ? states[run.status] + " · " + progress : states[run.status];
  $("run").hidden = busy;
  $("cancel").hidden = !busy;
  $("cancel").disabled = run.status === "stopping";
  for (const input of $("config").querySelectorAll("input,select")) input.disabled = busy;
  if (!$("section-options").hidden) updateRuleControls();
  $("sum-filter").hidden = summary ? !summary.sum_checks : !run.operation.startsWith("additive");
  $("impossible-filter").hidden = $("sum-filter").hidden;
  $("result-filter").hidden = summary ? !summary.result_checks : run.operation !== "multiplicativeDecompose";
  $("reconstruction-filter").hidden = !sectionCatalog.operations[run.operation];
  renderStatsRow("", summary, run.count);
  $("unsplit").textContent = "Parents without splits · " + (summary ? number(summary.parents_without_splits) : "—");
  const filtered = summary?.without_singleton_children;
  $("filtered-overview").hidden = !filtered;
  if (filtered) {
    renderStatsRow("filtered-", filtered, filtered.total_tests);
    $("filtered-excluded").textContent = "Cases excluded · " + number(summary.total_tests - filtered.total_tests);
  }
  $("stats").hidden = !summary;
  $("export").hidden = !summary;
  if (summary) {
    $("stats-body").replaceChildren(summaryTable(summary, "All cases"));
    if (filtered) $("stats-body").append(summaryTable(filtered, "Cases without a *1+0 child"));
    $("export").href = run.export_url ?? "/api/export?run=" + encodeURIComponent(run.id);
  }
}

async function observe(snapshot, preferred) {
  clearTimeout(pollTimer);
  const changed = run?.id !== snapshot.id;
  run = snapshot;
  if (changed) {
    shownCase = null;
    parentRequest++;
    caseRequest++;
    parent = null;
    parentOffset = caseIndex = 0;
    $("parent-count").textContent = "0";
    $("list-paging").hidden = true;
    $("parents").replaceChildren();
    $("search").value = "";
    $("filter").value = "all";
    // Older runs may use a former operation or name a concatenated preset.
    const operation = run.operation.startsWith("additiveConcat") ? "additiveConcatDecompose" : run.operation;
    const option = Array.from($("operation").options).find(item => item.value === operation);
    const name = option?.text ?? (operation === "additiveDecompose" ? "Additive · whole cosets" : operation);
    runCaseCount = run.summary?.total_tests ?? (option && caseCount(operation, run.start, run.end));
    $("run-settings").textContent = name + " · Sizes " + run.start + "–" + run.end + " · Ghosts " + (run.ghosts ? "on" : "off");
    $("run-settings").hidden = false;
    if (option) {
      $("operation").value = operation;
      $("start").value = run.start;
      $("end").value = run.end;
      $("ghosts").checked = run.ghosts;
      showRules(operation, run.section_options ?? run.summary?.section_options ?? sectionCatalog.operations[operation]);
    } else {
      $("config").reset();
      applyPreset($("operation").value, "mixed");
    }
    updatePreview();
    showError("");
  }
  updateOverview();
  if (["running", "stopping"].includes(run.status)) {
    empty("Running the tester", "Cases are being indexed as Python emits them.");
    pollTimer = setTimeout(async () => {
      try { await observe(await api("/api/status"), preferred); }
      catch (error) { showError(error.message); }
    }, 350);
    return;
  }
  if (run.status === "error") showError(run.error);
  await loadParents(preferred);
}

function selectedRange() {
  const start = $("start").valueAsNumber, end = $("end").valueAsNumber;
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start < 1 || end < start) {
    showError("Enter whole sizes with the end size at least as large as the start size.");
    return null;
  }
  return {start, end, ghosts: $("ghosts").checked};
}

async function launch(event, preferred) {
  event?.preventDefault();
  if (event && $("run").disabled) return;
  const range = selectedRange();
  if (!range) return;
  $("run").disabled = true;
  showError("");
  try {
    const params = {operation: $("operation").value, ...range};
    if (!$("section-options").hidden) params.section_options = selectedRules();
    await observe(await api("/api/run", {}, params), preferred);
  } catch (error) {
    // Another tab can start the first run while this one is opening.
    const current = await api("/api/status");
    if (["running", "stopping"].includes(current.status)) await observe(current);
    else showError(error.message);
  } finally { $("run").disabled = false; }
}

async function loadParents(preferred) {
  if (!run || ["running", "stopping"].includes(run.status)) return;
  const request = ++parentRequest;
  caseRequest++;
  try {
    const page = await api("/api/parents", {run: run.id, filter: $("filter").value,
                           q: $("search").value.trim(), offset: parentOffset});
    if (request !== parentRequest) return;
    $("parent-count").textContent = number(page.total);
    $("parents").replaceChildren();
    $("list-paging").hidden = page.total <= 40;
    $("parent-page").textContent = (parentOffset + 1) + "–" + (parentOffset + page.parents.length) + " of " + number(page.total);
    $("prev-parents").disabled = parentOffset === 0;
    $("next-parents").disabled = parentOffset + page.parents.length >= page.total;
    if (!page.parents.length) {
      parent = null;
      $("parents").append(element("p", "No matching parents", "no-results"));
      if (run.summary?.total_tests === 0) {
        empty("No eligible splits", "The tester produced zero cases for this range. Choose another range or operation.");
      } else if (run.count === 0) {
        empty("No cases recorded", "Run the tester to explore another configuration.");
      } else empty("No matching cases", "Change the parent search or case filter.");
      return;
    }
    for (const item of page.parents) {
      const button = element("button", undefined, "parent-row");
      button.dataset.parent = item.infon;
      button.append(element("span", item.infon), element("span", number(item.count)));
      button.addEventListener("click", () => selectParent(item));
      $("parents").append(button);
    }
    const target = preferred ?? parent?.infon;
    await selectParent(page.parents.find(p => p.infon === target) ?? page.parents[0]);
  } catch (error) { if (request === parentRequest) showError(error.message); }
}

async function selectParent(item) {
  parent = item;
  caseIndex = 0;
  for (const button of $("parents").children) {
    button.setAttribute("aria-pressed", String(button.dataset.parent === item.infon));
  }
  await loadCase(0);
}

async function loadCase(index) {
  if (!parent) return;
  const request = ++caseRequest;
  index = Math.max(0, Math.min(parent.count - 1, index));
  try {
    const row = await api("/api/case", {run: run.id, filter: $("filter").value, parent: parent.infon, offset: index});
    if (request !== caseRequest) return;
    caseIndex = index;
    $("empty").hidden = true;
    $("case").hidden = false;
    $("case-id").textContent = "Case #" + row.test;
    $("split-index").value = index + 1;
    $("split-index").max = parent.count;
    $("split-count").textContent = "of " + number(parent.count);
    $("prev").disabled = index === 0;
    $("next").disabled = index + 1 >= parent.count;
    $("raw").textContent = JSON.stringify(row, null, 2);
    renderStructure(row);
  } catch (error) { if (request === caseRequest) showError(error.message); }
}

const names = {left: "Left", right: "Right", both: "Shared", neither: "Unselected"};

function singletButton(id, description) {
  const button = element("button", String(id), "singlet");
  button.type = "button";
  button.dataset.singlet = id;
  button.title = description;
  button.setAttribute("aria-label", description);
  return button;
}

function viewRows(view, name) {
  const scroll = element("div", undefined, "view-scroll");
  const table = element("table", undefined, "view-rows");
  table.setAttribute("aria-label", name + " singlet views");
  function addRow(label, groups) {
    const row = table.insertRow();
    const heading = element("th", label);
    heading.scope = "row";
    row.append(heading);
    let slot = 0;
    for (const [group, ids] of groups.entries()) {
      for (const [offset, id] of ids.entries()) {
        const cell = row.insertCell();
        if (group > 0 && offset === 0) cell.className = "cycle-start";
        let description = name + " " + label.toLowerCase() + " slot " + slot + ", singlet " + id;
        if (label === "Value view") description += ", cycle " + group;
        cell.append(singletButton(id, description));
        slot++;
      }
    }
  }
  addRow("Frame", [view.frame]);
  addRow("Value view", view.cycles);
  scroll.append(table);
  return scroll;
}

function updateTrace(id) {
  selectedSinglet = id;
  for (const button of $("structure").querySelectorAll("button[data-singlet]")) {
    button.setAttribute("aria-pressed", String(id !== null && button.dataset.singlet === String(id)));
  }
  $("clear-trace").hidden = id === null;
  const status = $("trace-status");
  if (id === null) {
    status.textContent = "Select a singlet to see its zero-based slots. Vertical bars separate value cycles.";
    return;
  }
  status.replaceChildren(element("strong", "Singlet " + id));
  const slots = order => order.flatMap((label, slot) => label === id ? [slot] : []);
  const roles = ["parent", ...sides];
  if (shownCase.reconstruction) roles.push("reconstruction");
  for (const role of roles) {
    const view = shownCase[role];
    const frame = slots(view.frame);
    const value = slots(view.cycles.flat());
    const where = frame.length || value.length
      ? "frame " + (frame.join(", ") || "—") + " · value " + (value.join(", ") || "—")
      : "absent";
    status.append(element("span", capitalize(role) + " · " + where));
  }
}

function cycleFigure(cycle, index, memberships) {
  // A closed orbit per actual value cycle. Arrows follow array order and the
  // final arc returns to the first singlet. Node color comes from child frames.
  const figure = element("figure");
  const canvas = element("canvas");
  const n = cycle.length;
  const size = Math.max(119, Math.ceil(n * 35 / Math.PI + 42));
  const center = size / 2;
  const radius = n === 1 ? 23 : center - 17;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = canvas.height = Math.ceil(size * dpr);
  canvas.style.width = canvas.style.height = size + "px";
  canvas.setAttribute("aria-hidden", "true");
  const orbit = element("div", undefined, "orbit");
  orbit.append(canvas);
  figure.append(orbit, element("figcaption", "Cycle " + index));
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  ctx.lineWidth = 1.8;
  ctx.strokeStyle = "#79877c";
  ctx.beginPath();
  ctx.arc(center, center, radius, 0, 2 * Math.PI);
  ctx.stroke();
  for (let i = 0; i < n; i++) {
    const angle = (2 * Math.PI * i / n) - Math.PI / 2;
    const arrow = angle + Math.PI / n;
    ctx.save();
    ctx.translate(center + radius * Math.cos(arrow), center + radius * Math.sin(arrow));
    ctx.rotate(arrow + Math.PI / 2);
    ctx.beginPath(); ctx.moveTo(4.5, 0); ctx.lineTo(-3, -3.5); ctx.lineTo(-3, 3.5); ctx.closePath();
    ctx.fillStyle = "#647367"; ctx.fill();
    ctx.restore();
    const button = singletButton(cycle[i], "Parent cycle " + index + ", singlet " + cycle[i]);
    button.classList.add(memberships.get(cycle[i]));
    button.style.left = center + radius * Math.cos(angle) + "px";
    button.style.top = center + radius * Math.sin(angle) + "px";
    orbit.append(button);
  }
  return figure;
}

function childCard(row, side) {
  const child = row[side];
  const card = element("section", undefined, "child " + side + "-child");
  const head = element("div", undefined, "child-head");
  head.append(element("h3", capitalize(side) + " child"), element("span", capitalize(child.status), "badge " + child.status));
  const split = row.split[side];
  let assignment = "Section size " + split;
  if (Array.isArray(split)) {
    assignment = "Parent cycle" + (split.length === 1 ? " " : "s ") + split.join(", ");
  } else if (row.operation === "additivePrefixDecompose") {
    assignment = side === "left" ? "Prefix length " + split
                                  : "Shared singlet " + row.parent.frame[0] + " · suffix length " + (split - 1);
  } else if (row.operation.startsWith("additiveConcat")) {
    assignment = (side === "left" ? "Prefix length " : "Suffix length ") + split;
  }
  card.append(head, element("strong", child.infon, "infon"), element("p", assignment, "assign"));
  card.append(viewRows(child, capitalize(side) + " child"));
  const entries = element("dl");
  const field = (key, text) => entries.append(element("dt", key), element("dd", text));
  if (child.strategy_triggered !== undefined) {
    let decision = "Skipped";
    if (child.strategy_triggered) decision = row.ghosts ? "Applied" : "Planned (ghosts off)";
    field("Ghost strategy", decision);
  }
  if (child.reassigned_crossing) {
    const {source, target} = child.reassigned_crossing;
    const owner = side === "left" ? "counted at target" : "excluded at source";
    field(row.ghosts ? "Reassigned crossing" : "Planned reassignment", source + " → " + target + " · " + owner);
  }
  // Show the actual edge used to start getValue(), even if a later edge
  // fails validation. The displayed infon and verdict always come from Python.
  const origin = child.frame[0];
  const cycleAtOrigin = child.cycles.find(cycle => cycle.includes(origin));
  if (cycleAtOrigin) {
    const successor = cycleAtOrigin[(cycleAtOrigin.indexOf(origin) + 1) % cycleAtOrigin.length];
    field("Origin edge", origin + " → " + successor + " · local slot 0 → " + child.frame.indexOf(successor));
  }
  entries.append(element("dt", "Value cycles"));
  for (const cycle of child.cycles) entries.append(element("dd", cycle.concat(cycle[0]).join(" → ")));
  if (child.ghost_moves_needed.length) {
    entries.append(element("dt", row.ghosts ? "Ghost moves applied" : "Ghost moves needed"));
    for (const move of child.ghost_moves_needed) {
      entries.append(element("dd", "Singlet " + move.singlet + " · " + move.from + " → " + move.to));
    }
  }
  card.append(entries);
  return card;
}

function describeSumDiagnosis(diagnosis, row) {
  if (diagnosis === "impossible") {
    const maximum = row.left.frame.length + row.right.frame.length - 2;
    return "Cannot be fixed at these sizes · maximum sum " + maximum;
  }
  return {left: "Left must change", right: "Right must change", both: "Both must change",
          ambiguous: "Either operand could change"}[diagnosis];
}

function renderReconstruction(row) {
  const panel = $("reconstruction");
  panel.hidden = !sectionCatalog.operations[row.operation];
  if (panel.hidden) {
    panel.replaceChildren();
    return;
  }
  const rebuilt = row.reconstruction;
  if (!rebuilt) {
    panel.textContent = "Run these tests again to see the reconstructed parent.";
    return;
  }
  const heading = element("div", undefined, "child-head");
  heading.append(element("h3", "Reconstructed parent"));
  const checks = element("div", undefined, "reconstruction-checks");
  for (const [label, matches] of [["Frame", rebuilt.frame_matches], ["Value cycles", rebuilt.cycles_match]]) {
    checks.append(element("span", label + (matches ? " · match" : " · mismatch"), "badge " + (matches ? "correct" : "incorrect")));
  }
  checks.setAttribute("aria-label", "Comparison with the original parent");
  heading.append(checks);
  const edges = rebuilt.backward_links;
  const step = edges.left.length + edges.right.length;
  const details = element("details");
  details.open = Boolean(panel.querySelector("details[open]"));
  details.append(element("summary", "Reconstruction from child links · step " + step));
  for (const side of sides) {
    const links = edges[side].map(([source, target]) => source + " → " + target);
    details.append(element("p", capitalize(side) + " backward links (" + links.length + ") · " + (links.join(", ") || "none")));
  }
  const rightStart = row.operation === "additivePrefixDecompose" ? 1 : 0;
  const walk = row.left.cycles.flat().concat(row.right.cycles.flat().slice(rightStart));
  details.append(element("p", "Joined traversal · [" + walk.join(", ") + "]"));
  panel.replaceChildren(heading, element("strong", rebuilt.infon, "infon"),
    viewRows(rebuilt, "Reconstructed parent"), details);
}

function renderStructure(row) {
  // Labels identify singlets within one parent's frame. Keep the trace when
  // switching its splits, and start fresh for a different parent or run.
  if (shownCase?.parent.infon !== row.parent.infon) selectedSinglet = null;
  shownCase = row;
  $("parent-name").textContent = row.parent.infon;
  $("parent-views").replaceChildren(viewRows(row.parent, "Parent"));
  const left = new Set(row.left.frame), right = new Set(row.right.frame);
  const memberships = new Map();
  for (const s of row.parent.frame) {
    let membership = left.has(s) ? "left" : "neither";
    if (right.has(s)) membership = left.has(s) ? "both" : "right";
    memberships.set(s, membership);
  }
  const used = new Set(memberships.values());
  $("legend").replaceChildren();
  for (const [key, label] of Object.entries(names)) {
    if (!used.has(key)) continue;
    const item = element("span");
    item.append(element("i", undefined, "dot " + key), document.createTextNode(label));
    $("legend").append(item);
  }
  $("plot").replaceChildren(...row.parent.cycles.map((cycle, i) => cycleFigure(cycle, i, memberships)));
  $("children").replaceChildren(...sides.map(side => childCard(row, side)));
  renderReconstruction(row);
  const product = row.result_check;
  const check = product ?? row.sum_check;
  $("sum-check").hidden = !check;
  if (check) {
    const verdict = {correct: "Matches parent", incorrect: product ? "Result mismatch" : "Sum mismatch", invalid: "Unreadable child"};
    const firstTerm = product ? (check.left ?? "?") + " × " + check.radix : (check.left ?? "?");
    const matchesValue = product ? check.value === check.parent : check.status === "correct";
    const comparison = check.status === "invalid" ? " · parent " : (matchesValue ? " = " : " ≠ ");
    const equation = firstTerm + " + " + (check.right ?? "?") + comparison + check.parent;
    $("sum-check").replaceChildren(element("span", product ? "Joined value" : "Child sum", "field-label"),
      element("strong", equation), element("span", verdict[check.status], "badge " + check.status));
    if (product && check.size !== row.parent.frame.length) {
      $("sum-check").append(element("span", "Joined size " + check.size + " ≠ parent size " + row.parent.frame.length));
    }
    const diagnosis = describeSumDiagnosis(row.sum_diagnosis, row);
    if (diagnosis) $("sum-check").append(element("span", diagnosis));
  }
  updateTrace(selectedSinglet);
}

function selectTab(json) {
  $("structure-tab").setAttribute("aria-pressed", String(!json));
  $("json-tab").setAttribute("aria-pressed", String(json));
  $("structure").hidden = json;
  $("raw").hidden = !json;
}

$("config").addEventListener("submit", launch);
$("compare").onclick = () => {
  const range = selectedRange();
  if (!range) return;
  showError("");
  const url = new URL(sectionCatalog.comparison_url, location.origin);
  url.search = new URLSearchParams(range);
  const report = window.open(url, "_blank", "popup,width=1280,height=820");
  if (report) report.opener = null;
  else showError("Allow pop-ups for this explorer to open the comparison window.");
};
$("structure").addEventListener("click", event => {
  const button = event.target.closest("button[data-singlet]");
  if (button) updateTrace(Number(button.dataset.singlet));
});
$("clear-trace").onclick = () => updateTrace(null);
$("cancel").onclick = async () => {
  try { await observe(await api("/api/cancel", {}, {id: run.id})); }
  catch (error) { showError(error.message); }
};
$("search").oninput = () => {
  clearTimeout(searchTimer);
  parentOffset = 0;
  searchTimer = setTimeout(loadParents, 120);
};
$("filter").onchange = () => { parentOffset = 0; loadParents(); };
$("prev-parents").onclick = () => { parentOffset -= 40; loadParents(); };
$("next-parents").onclick = () => { parentOffset += 40; loadParents(); };
$("prev").onclick = () => loadCase(caseIndex - 1);
$("next").onclick = () => loadCase(caseIndex + 1);
$("split-index").onchange = () => {
  const index = $("split-index").valueAsNumber;
  if (Number.isInteger(index)) loadCase(index - 1);
  else $("split-index").value = caseIndex + 1;
};
$("split-index").onkeydown = event => { if (event.key === "Enter") event.target.blur(); };
$("structure-tab").onclick = () => selectTab(false);
$("json-tab").onclick = () => selectTab(true);

try {
  if (browserTester) $("status").textContent = "Loading Python…";
  sectionCatalog = await api("/api/section-options");
  $("compare").hidden = !sectionCatalog.comparison_url;
  buildRuleControls();
  $("operation").onchange = () => {
    const operation = $("operation").value;
    if (sectionCatalog.operations[operation]) {
      applyPreset(operation, operation === "additivePrefixDecompose" ? "mixed" : "crossing-reassignment");
    } else showRules(operation);
    updatePreview();
  };
  $("section-options").onchange = event => {
    if (event.target !== $("preset")) return updateRuleControls();
    applyPreset($("operation").value, $("preset").value);
    updatePreview();
  };
  for (const id of ["start", "end", "ghosts"]) {
    $(id).addEventListener("input", () => {
      if (!$("section-options").hidden) updateRuleControls();
      updatePreview();
    });
  }
  const current = await api("/api/status");
  // The opening example uses a real run. Refreshing reconnects to the latest run.
  if (current.status === "idle") {
    // Always open with the bounded example, even if the browser restored old form fields.
    $("config").reset();
    applyPreset($("operation").value, "mixed");
    updatePreview();
    await launch(null, "*6+2");
  } else await observe(current, "*6+2");
  $("run").disabled = false;
} catch (error) { showError(error.message); }
