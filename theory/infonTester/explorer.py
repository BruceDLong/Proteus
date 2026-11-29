#!/usr/bin/env python3
"""Run python3 theory/infonTester/explorer.py and open http://127.0.0.1:8765/.

The page keeps the latest run until another run starts or the server exits.
Use Export JSONL to keep a completed run. Ctrl-C stops the server.
"""
import argparse
from contextlib import closing
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile
from threading import Lock, Thread
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from additive_sections import CONCAT_PRESETS, SHARED_FIRST_PRESETS, SectionDecomposition
from infTester import OPERATIONS, configured_operation
from prefix_sections import sum_diagnosis


HERE = Path(__file__).resolve().parent
ASSETS = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript"), "/compare": ("compare.html", "text/html"),
          "/compare.js": ("compare.js", "text/javascript")}
FILTERS = {
    "all": "1", "correct": "ls = 'correct' AND rs = 'correct'",
    "incorrect": "(ls = 'incorrect' OR rs = 'incorrect')",
    "invalid": "(ls = 'invalid' OR rs = 'invalid')", "ghosts": "ghosts > 0",
    "sum_mismatch": "json_extract(line, '$.sum_check.status') = 'incorrect'",
    # Use the stored frame sizes so the filter also works on earlier runs.
    "sum_impossible": """json_extract(line, '$.sum_check.parent') >
                         json_array_length(line, '$.left.frame') + json_array_length(line, '$.right.frame') - 2""",
    "result_mismatch": "json_extract(line, '$.result_check.status') = 'incorrect'",
    "reconstruction_mismatch": """(json_extract(line, '$.reconstruction.frame_matches') = 0 OR
                                   json_extract(line, '$.reconstruction.cycles_match') = 0)""",
}


def run_settings(args):
    op, start, end, ghosts = (args.get(k) for k in ("operation", "start", "end", "ghosts"))
    if (op not in OPERATIONS or type(start) is not int or type(end) is not int
            or not 1 <= start <= end or type(ghosts) is not bool):
        raise ValueError("Choose an operation and whole sizes with 1 ≤ start ≤ end.")
    return op, start, end, ghosts


def preset_summary(args):
    """Run one named preset independently of the inspector and its case database."""
    op, start, end, ghosts = run_settings(args)
    preset = args.get("preset")
    if op not in ("additivePrefixDecompose", "additiveConcatDecompose") or not isinstance(preset, str):
        raise ValueError("Choose a named shared-first or concatenated preset.")
    configured_operation(op, preset=preset)
    result = subprocess.run([sys.executable, str(HERE / "infTester.py"), op,
                             "--start-size", str(start), "--end-size", str(end), "--preset", preset,
                             "--ghosts" if ghosts else "--no-ghosts", "--summary-only"],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "The tester could not complete this preset.")
    return json.loads(result.stdout)


class Runs:
    """Keep the latest run for this local session. SQLite holds the full JSON lines."""
    def __init__(self, directory):
        self.db = Path(directory) / "cases.sqlite"
        self.lock = Lock()
        self.state = {"status": "idle"}
        self.worker = self.process = None
        with closing(sqlite3.connect(self.db)) as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE cases(run TEXT, id INTEGER PRIMARY KEY, parent TEXT,
                                   ls TEXT, rs TEXT, ghosts INTEGER, line TEXT);
                CREATE INDEX by_parent ON cases(run, parent, id);
            """)

    def snapshot(self, run=None):
        with self.lock:
            if run is not None and run != self.state.get("id"):
                raise LookupError("This run was replaced. Reload to see the current run.")
            return self.state.copy()

    def start(self, args):
        op, start, end, ghosts = run_settings(args)
        rules = configured_operation(op, **args.get("section_options", {}))
        with self.lock:
            if self.worker and self.worker.is_alive():
                raise RuntimeError("A run is already in progress.")
            run = uuid4().hex
            self.state = dict(id=run, status="running", operation=op, start=start, end=end,
                              ghosts=ghosts, count=0, summary=None)
            command = [sys.executable, "-u", str(HERE / "infTester.py"), op,
                       "--start-size", str(start), "--end-size", str(end)]
            if isinstance(rules, SectionDecomposition):
                options = rules.options
                self.state["section_options"] = options.record()
                command.extend(["--closure", options.closure, "--trigger", *options.trigger,
                                "--strategy", *options.strategy])
            if ghosts:
                command.append("--ghosts")
            self.worker = Thread(target=self.collect, args=(run, command), daemon=True)
            self.worker.start()
            return self.state.copy()

    def collect(self, run, command):
        count, summary, error = 0, None, ""
        try:
            with closing(sqlite3.connect(self.db)) as db, TemporaryFile(mode="w+t") as errors:
                db.execute("DELETE FROM cases")
                db.commit()
                with self.lock:
                    if self.state["status"] == "stopping":
                        self.state["status"] = "cancelled"
                        return
                    self.process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors,
                                                    text=True, encoding="utf-8")
                with self.process.stdout as output:
                    for line in output:
                        row = json.loads(line)
                        if row["type"] == "summary":
                            summary = row
                            continue
                        left, right = row["left"], row["right"]
                        moves = len(left["ghost_moves_needed"]) + len(right["ghost_moves_needed"])
                        db.execute("INSERT INTO cases VALUES (?, ?, ?, ?, ?, ?, ?)",
                                   (run, row["test"], row["parent"]["infon"], left["status"],
                                    right["status"], moves, line.rstrip("\n")))
                        count += 1
                        if count % 256 == 0:
                            db.commit()
                            with self.lock:
                                self.state["count"] = count
                db.commit()
                code = self.process.wait()
                if code or not summary or summary["total_tests"] != count:
                    errors.seek(0)
                    error = errors.read().strip() or "The tester ended without a matching summary."
        except Exception as exc:
            error = str(exc)
            if self.process:
                self.process.kill()
                self.process.wait()
            # A partial final line can be interrupted before its batch commits.
            with closing(sqlite3.connect(self.db)) as db:
                count = db.execute("SELECT count(*) FROM cases WHERE run = ?", (run,)).fetchone()[0]
        finally:
            with self.lock:
                cancelled = self.state["status"] in ("cancelled", "stopping")
                status = "cancelled" if cancelled else ("error" if error else "complete")
                self.state.update(status=status, count=count, summary=summary if status == "complete" else None,
                                  error=error if status == "error" else "")
                self.process = None

    def cancel(self, run):
        with self.lock:
            if run != self.state.get("id"):
                raise LookupError("This run was replaced.")
            if self.state["status"] == "running":
                self.state["status"] = "stopping"
                if self.process:
                    self.process.terminate()

    def close(self):
        self.cancel(self.state.get("id"))
        if self.worker:
            self.worker.join()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_data(self, data, mime="application/json", status=200):
        if mime == "application/json":
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def handle_request(self):
        # Only the local page can launch or cancel processes.
        port = self.server.server_port
        host = self.headers.get("Host", "")
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if host not in hosts or self.headers.get("Origin") not in (None, "http://" + host):
            self.send_data({"error": "Local requests only."}, status=403)
            return
        url = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        runs = self.server.runs
        if self.command == "POST":
            length = int(self.headers.get("Content-Length", 0))
            if self.headers.get_content_type() != "application/json" or not 0 < length <= 4096:
                raise ValueError("Expected a JSON request.")
            args = json.loads(self.rfile.read(length))
            if not isinstance(args, dict):
                raise ValueError("Expected a JSON object.")
            if url.path == "/api/run":
                self.send_data(runs.start(args), status=202)
                return
            if url.path == "/api/preset-summary":
                self.send_data(preset_summary(args))
                return
            if url.path == "/api/cancel":
                runs.cancel(args.get("id"))
                self.send_data(runs.snapshot())
                return
        elif url.path in ASSETS:
            name, mime = ASSETS[url.path]
            self.send_data((HERE / "web" / name).read_bytes(), mime)
            return
        elif url.path == "/api/status":
            self.send_data(runs.snapshot())
            return
        elif url.path == "/api/section-options":
            self.send_data({"comparison_url": "/compare",
                            "presets": {k: v.record() for k, v in CONCAT_PRESETS.items()},
                            "shared_first_presets": {k: v.record() for k, v in SHARED_FIRST_PRESETS.items()},
                            "operations": {k: rules.options.record() for k, rules in OPERATIONS.items()
                                           if isinstance(rules, SectionDecomposition)}})
            return
        elif url.path in ("/api/parents", "/api/case", "/api/export"):
            state = runs.snapshot(query.get("run", ""))
            run = state["id"]
            condition = FILTERS.get(query.get("filter", "all"))
            if condition is None:
                raise ValueError("Unknown case filter.")
            offset = max(0, int(query.get("offset", 0)))
            with closing(sqlite3.connect(runs.db)) as db:
                if url.path == "/api/parents":
                    # Group before paging. One zero-valued parent alone can have 65,534 cases at size 16.
                    groups = db.execute(f"""
                        SELECT parent, count(*), count(*) OVER () FROM cases
                        WHERE run = ? AND {condition} AND instr(parent, ?) > 0
                        GROUP BY parent ORDER BY min(id) LIMIT 40 OFFSET ?
                    """, (run, query.get("q", "").strip(), offset)).fetchall()
                    self.send_data({"parents": [{"infon": p, "count": n} for p, n, _ in groups],
                                    "total": groups[0][2] if groups else 0})
                elif url.path == "/api/case":
                    result = db.execute(f"""SELECT line FROM cases WHERE run = ? AND parent = ?
                                            AND {condition} ORDER BY id LIMIT 1 OFFSET ?""",
                                        (run, query.get("parent", ""), offset)).fetchone()
                    if result is None:
                        raise LookupError("No matching case.")
                    row = json.loads(result[0])
                    if "sum_check" in row and "sum_diagnosis" not in row:
                        row["sum_diagnosis"] = sum_diagnosis(row["sum_check"], len(row["left"]["frame"]),
                                                             len(row["right"]["frame"]))
                    self.send_data(row)
                else:
                    if state["status"] != "complete":
                        raise RuntimeError("Finish the run before exporting.")
                    # Pin the read snapshot before sending headers so a new run cannot mix exports.
                    db.execute("BEGIN")
                    rows = db.execute("SELECT line FROM cases WHERE run = ? ORDER BY id", (run,))
                    indexed = db.execute("SELECT count(*) FROM cases WHERE run = ?", (run,)).fetchone()[0]
                    if indexed != state["count"]:
                        raise LookupError("This run was replaced.")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/x-ndjson")
                    self.send_header("Content-Disposition", 'attachment; filename="infTester-results.jsonl"')
                    self.end_headers()
                    for (line,) in rows:
                        self.wfile.write((line + "\n").encode())
                    self.wfile.write((json.dumps(state["summary"]) + "\n").encode())
            return
        else:
            self.send_data({"error": "Page not found."}, status=404)
            return
        self.send_data({"error": "Unknown action."}, status=404)

    def do_GET(self):
        try:
            self.handle_request()
        except (ValueError, TypeError) as exc:
            self.send_data({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        except LookupError as exc:
            self.send_data({"error": str(exc)}, status=HTTPStatus.NOT_FOUND)
        except RuntimeError as exc:
            self.send_data({"error": str(exc)}, status=HTTPStatus.CONFLICT)
        except (BrokenPipeError, ConnectionResetError):
            pass

    do_POST = do_GET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="infon-explorer-") as directory:
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
            server.runs = Runs(directory)
            print(f"Infon explorer: http://127.0.0.1:{server.server_port}/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.runs.close()


if __name__ == "__main__":
    main()
