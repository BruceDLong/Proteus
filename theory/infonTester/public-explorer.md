# Public Infon Explorer

Open `explorer.html` to inspect cases and compare presets. The static site serves the same Python model, decomposition rules and tester used by the command line. A dedicated worker runs Python on the visitor’s device. The comparison window has its own worker. Export JSONL saves a completed run. When browser storage is available, refreshing the inspector can reopen the most recently completed run in that browser.

**Download Python** gives visitors the source folder, including the desktop explorer and tests. With Python 3.10 or later, unzip the archive and run `python3 infonTester/explorer.py`. Open the local address it prints.

## Using the tester from another page on this site

Import the browser client from the published assets. The first request loads the site’s copy of the Python runtime. For example, a page in `infonApps/` can run a preset and read the same summary shown in the comparison table.

```js
import {request} from "./assets/infonTester/web/browser-client.js";

const summary = await request("/api/preset-summary", {}, {
  operation: "additiveConcatDecompose",
  preset: "crossing-reassignment",
  start: 1, end: 24, ghosts: true
});
console.log(summary.representable_reconstructions);
```

The action names are messages to the browser worker. Each worker fetches a fixed list of source modules. The web host serves ordinary static files. The included Apache configuration serves Python as plain text and disables CGI in the source directory.

## Building the site

From this directory, run `python3 build_public.py /tmp/infon-explorer-site` with a fresh output path. It produces `explorer.html`, `explorer-compare.html`, the source directory and ZIP under `assets/`, and a versioned runtime directory. The build checks the pinned runtime and license downloads before packaging. Publish the two pages and these three assets entries together over HTTPS. The directory’s existing landing page and other apps have their own files.

The browser downloads the self-hosted Pyodide runtime on first use. Running the tester in a worker allows the inspector to stay responsive during a sweep. [Pyodide worker documentation](https://pyodide.org/en/stable/usage/webworker.html)
