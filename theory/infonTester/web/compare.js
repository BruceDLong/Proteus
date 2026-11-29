const table = document.getElementById("comparison");
const scope = document.getElementById("case-set");
const progress = document.getElementById("progress");
const metricCount = table.tHead.rows[0].cells.length - 1;
const presets = [];
const number = new Intl.NumberFormat();
const browserTester = document.documentElement.hasAttribute("data-browser-runner")
  ? await import("./browser-client.js") : null;

async function request(path, body) {
  if (browserTester) return browserTester.request(path, {}, body);
  const options = body && {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)};
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw Error(data.error || response.statusText);
  return data;
}

function addGroup(title, operation, rules) {
  const body = table.createTBody();
  const heading = document.createElement("th");
  heading.scope = "rowgroup";
  heading.colSpan = metricCount + 1;
  heading.textContent = title;
  body.insertRow().append(heading);
  for (const name of Object.keys(rules)) {
    const row = body.insertRow();
    const label = document.createElement("th");
    label.scope = "row";
    label.textContent = name;
    row.append(label);
    const message = row.insertCell();
    message.colSpan = metricCount;
    message.className = "preset-status";
    message.textContent = "Waiting";
    presets.push({name, operation, row, message});
  }
}

function showStats(preset) {
  const stats = scope.value === "all" ? preset.summary : preset.summary.without_singleton_children;
  const fits = stats.representable_reconstructions;
  const values = [stats.total_tests, stats.left.correct, stats.right.correct, stats.sum_checks.correct,
                  stats.exact_reconstructions, fits ? number.format(fits.exact) + " / " + number.format(fits.total) : "—",
                  stats.tests_needing_ghosts, stats.left.ghost_operations_needed + stats.right.ghost_operations_needed];
  const cells = values.map(value => {
    const cell = document.createElement("td");
    cell.textContent = typeof value === "number" ? number.format(value) : value;
    return cell;
  });
  preset.row.replaceChildren(preset.row.cells[0], ...cells);
}

scope.onchange = () => {
  for (const preset of presets) if (preset.summary) showStats(preset);
};

async function compare() {
  const query = new URLSearchParams(location.search);
  const start = Number(query.get("start") ?? 1), end = Number(query.get("end") ?? 24);
  const ghosts = query.get("ghosts") ?? "true";
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start < 1 || end < start ||
      !["true", "false"].includes(ghosts)) {
    throw Error("Choose a valid size range and ghost setting in the explorer.");
  }
  document.getElementById("settings").textContent = "Sizes " + start + "–" + end + " · Ghosts " + (ghosts === "true" ? "on" : "off");
  const catalog = await request("/api/section-options");
  addGroup("Shared-first prefix", "additivePrefixDecompose", catalog.shared_first_presets);
  addGroup("Concatenated summands", "additiveConcatDecompose", catalog.presets);

  let completed = 0;
  for (const preset of presets) {
    progress.textContent = "Running preset " + (completed + 1) + " of " + presets.length;
    preset.message.textContent = "Running…";
    try {
      preset.summary = await request("/api/preset-summary", {
        operation: preset.operation, preset: preset.name, start, end, ghosts: ghosts === "true"
      });
      showStats(preset);
    } catch (error) {
      preset.message.textContent = "Failed · " + error.message;
      preset.message.classList.add("failed");
    }
    completed++;
  }
  const failed = presets.filter(preset => !preset.summary).length;
  progress.dataset.state = failed ? "error" : "complete";
  progress.textContent = (completed - failed) + " of " + presets.length + " complete" + (failed ? " · " + failed + " failed" : "");
}

compare().catch(error => {
  progress.dataset.state = "error";
  progress.textContent = error.message;
});
