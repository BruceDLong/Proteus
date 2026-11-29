"""Exercise the local explorer API with the actual tester and a temporary database."""
from http.server import ThreadingHTTPServer
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from explorer import Handler, HERE, Runs
from infTester import run_tests


class ExplorerTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.runs = Runs(directory.name)
        self.addCleanup(self.server.runs.close)
        self.addCleanup(self.server.server_close)
        Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def request(self, path, **params):
        with urlopen(self.base + path + "?" + urlencode(params)) as response:
            return response.read()

    def post(self, path, options):
        request = Request(self.base + path, data=json.dumps(options).encode(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request) as response:
            return json.load(response)

    def run_range(self, operation, start, end, *, ghosts=False, **settings):
        options = {"operation": operation, "start": start, "end": end, "ghosts": ghosts, **settings}
        run = self.post("/api/run", options)["id"]
        self.server.runs.worker.join(timeout=10)
        self.assertEqual(json.loads(self.request("/api/status"))["status"], "complete")
        return run

    def test_ordered_splits_and_export_match_cli(self):
        run = self.run_range("additiveDecompose", 6, 6)
        parents = json.loads(self.request("/api/parents", run=run, q="*6+2"))
        self.assertEqual(parents["parents"], [{"infon": "*6+2", "count": 2}])
        for offset, expected in enumerate(([0, 2, 4], [1, 3, 5])):
            row = json.loads(self.request("/api/case", run=run, parent="*6+2", offset=offset))
            self.assertEqual(row["left"]["frame"], expected)
        cli = subprocess.check_output([sys.executable, str(HERE / "infTester.py"), "additiveDecompose",
                                       "--start-size", "6", "--end-size", "6"])
        self.assertEqual(self.request("/api/export", run=run), cli)

    def test_comparison_uses_preset_summaries_and_preserves_current_cases(self):
        run = self.run_range("additiveDecompose", 6, 6)
        export = self.request("/api/export", run=run)
        catalog = json.loads(self.request("/api/section-options"))
        for op, presets in (("additivePrefixDecompose", catalog["shared_first_presets"]),
                            ("additiveConcatDecompose", catalog["presets"])):
            for name in presets:
                for ghosts in (False, True):
                    with self.subTest(op=op, preset=name, ghosts=ghosts):
                        options = dict(operation=op, preset=name, start=3, end=6, ghosts=ghosts)
                        actual = self.post("/api/preset-summary", options)
                        self.assertEqual(actual, list(run_tests(op, 3, 6, ghosts, preset=name))[-1])
        self.assertEqual(json.loads(self.request("/api/status"))["id"], run)
        self.assertEqual(self.request("/api/export", run=run), export)

    def test_comparison_rejects_unknown_presets_and_invalid_ranges(self):
        inputs = dict(operation="additiveConcatDecompose", preset="crossing-reassignment", start=1, end=1, ghosts=True)
        self.assertEqual(self.post("/api/preset-summary", inputs)["total_tests"], 0)
        for change in ({"start": 2}, {"end": False}, {"ghosts": "false"}, {"operation": "additiveDecompose"},
                       {"preset": "mixed"}, {"preset": None}):
            with self.subTest(change=change), self.assertRaises(HTTPError) as error:
                self.post("/api/preset-summary", {**inputs, **change})
            self.assertEqual(error.exception.code, 400)

    def test_filtered_offsets_use_only_matching_cases(self):
        run = self.run_range("multiplicativeDecompose", 6, 8)
        for parent, status in (("*6+3", "incorrect"), ("*8+3", "invalid")):
            row = json.loads(self.request("/api/case", run=run, parent=parent, filter=status))
            self.assertEqual(row["left"]["status"], status)
            self.assertEqual(row["right"]["status"], "correct")

    def test_product_result_counts_export_and_mismatch_filter(self):
        run = self.run_range("multiplicativeDecompose", 1, 12)
        *cases, summary = [json.loads(line) for line in self.request("/api/export", run=run).splitlines()]
        self.assertEqual(summary["result_checks"], {"correct": 250, "incorrect": 5, "invalid": 9})
        self.assertEqual(summary["without_singleton_children"]["result_checks"],
                         {"correct": 95, "incorrect": 5, "invalid": 9})
        for status, count in summary["result_checks"].items():
            self.assertEqual(sum(r["result_check"]["status"] == status for r in cases), count)
        query = dict(run=run, filter="result_mismatch")
        parents = json.loads(self.request("/api/parents", q="*6+3", **query))
        self.assertEqual(parents["parents"], [{"infon": "*6+3", "count": 1}])
        bad = json.loads(self.request("/api/case", parent="*6+3", **query))
        self.assertEqual((bad["result_check"]["value"], bad["result_check"]["parent"]), (5, 3))
        unreadable = json.loads(self.request("/api/case", run=run, parent="*8+3", filter="invalid"))
        self.assertEqual(unreadable["result_check"]["status"], "invalid")
        self.assertIsNone(unreadable["result_check"]["value"])

    def test_shared_prefix_sum_filter_and_export(self):
        run = self.run_range("additivePrefixDecompose", 5, 5)
        cases = [json.loads(line) for line in self.request("/api/export", run=run).splitlines()]
        summary = cases.pop()
        self.assertEqual(summary["total_tests"], 25)
        for status, count in summary["sum_checks"].items():
            self.assertGreater(count, 0)
            self.assertEqual(count, sum(row["sum_check"]["status"] == status for row in cases))
        parent = "*5+1"
        failures = [r for r in cases if r["parent"]["infon"] == parent
                    and r["sum_check"]["status"] == "incorrect"]
        query = dict(run=run, filter="sum_mismatch")
        parents = json.loads(self.request("/api/parents", q=parent, **query))
        self.assertEqual(parents["parents"], [{"infon": parent, "count": len(failures)}])
        for i, expected in enumerate(failures):
            self.assertEqual(json.loads(self.request("/api/case", parent=parent, offset=i, **query)), expected)

    def test_reconstruction_counts_and_filtered_cases_agree_with_ordered_views(self):
        for ghosts, options in ((True, {}), (False, {}), (True, dict(trigger="always", strategy="parent-projection"))):
            with self.subTest(ghosts=ghosts, options=options):
                run = self.run_range("additivePrefixDecompose", 1, 5, ghosts=ghosts, section_options=options)
                *cases, summary = [json.loads(line) for line in self.request("/api/export", run=run).splitlines()]
                mismatches = {}
                kept_exact = 0
                for case in cases:
                    original, rebuilt = case["parent"], case["reconstruction"]
                    if rebuilt["frame"] != original["frame"] or rebuilt["cycles"] != original["cycles"]:
                        mismatches.setdefault(original["infon"], []).append(case["test"])
                    elif case["left"]["infon"] != "*1+0" and case["right"]["infon"] != "*1+0":
                        kept_exact += 1
                self.assertEqual(summary["exact_reconstructions"], len(cases) - sum(map(len, mismatches.values())))
                self.assertEqual(summary["without_singleton_children"]["exact_reconstructions"], kept_exact)
                query = dict(run=run, filter="reconstruction_mismatch")
                parents = json.loads(self.request("/api/parents", **query))["parents"]
                self.assertEqual({p["infon"]: p["count"] for p in parents},
                                 {parent: len(ids) for parent, ids in mismatches.items()})
                for parent, ids in mismatches.items():
                    for offset, expected in enumerate(ids):
                        case = json.loads(self.request("/api/case", parent=parent, offset=offset, **query))
                        self.assertEqual(case["test"], expected)

    def test_concatenated_summands_mismatch_and_singleton(self):
        run = self.run_range("additiveConcatDecompose", 1, 6)
        summary = json.loads(self.request("/api/status"))["summary"]
        self.assertEqual((summary["total_tests"], summary["parents_without_splits"]), (70, 1))
        self.assertEqual(summary["representable_reconstructions"], {"exact": 42, "total": 55})
        self.assertEqual(summary["without_singleton_children"]["representable_reconstructions"], {"exact": 17, "total": 26})
        mismatch = json.loads(self.request("/api/case", run=run, parent="*2+1", filter="reconstruction_mismatch"))
        self.assertTrue(mismatch["reconstruction"]["frame_matches"])
        self.assertFalse(mismatch["reconstruction"]["cycles_match"])
        query = dict(run=run, parent="*6+5", filter="sum_mismatch")
        row = json.loads(self.request("/api/case", offset=2, **query))
        self.assertEqual(row["split"], {"left": 3, "right": 3})
        self.assertEqual(row["left"]["cycles"], [[0, 5, 4]])
        self.assertEqual(row["right"]["cycles"], [[3, 2, 1]])
        self.assertEqual(row["sum_check"], {"left": 2, "right": 2, "parent": 5, "status": "incorrect"})

    def test_custom_rules_survive_reload_and_export(self):
        options = dict(closure="first-return", trigger=["invalid", "always"], strategy=["wrap-count", "parent-projection"])
        run = self.run_range("additivePrefixDecompose", 5, 8, ghosts=True, section_options=options)
        state = json.loads(self.request("/api/status"))
        self.assertEqual(state["section_options"], options)
        self.assertEqual(state["summary"]["section_options"], options)
        cli = subprocess.check_output([sys.executable, str(HERE / "infTester.py"), "additivePrefixDecompose",
                                       "--start-size", "5", "--end-size", "8", "--ghosts", "--closure", "first-return",
                                       "--trigger", *options["trigger"], "--strategy", *options["strategy"]])
        self.assertEqual(self.request("/api/export", run=run), cli)

    def test_crossing_reassignment_reference_run(self):
        run = self.run_range("additiveConcatDecompose", 1, 24, ghosts=True,
                             section_options={"preset": "crossing-reassignment"})
        summary = json.loads(self.request("/api/status"))["summary"]
        self.assertEqual(summary["total_tests"], 4600)
        self.assertEqual(summary["sum_checks"], {"correct": 4324, "incorrect": 276, "invalid": 0})
        self.assertEqual(summary["exact_reconstructions"], 4324)
        self.assertEqual(summary["representable_reconstructions"], {"exact": 4324, "total": 4324})
        filtered = summary["without_singleton_children"]
        self.assertEqual(filtered["total_tests"], 4004)
        self.assertEqual(filtered["sum_checks"], {"correct": 3773, "incorrect": 231, "invalid": 0})
        self.assertEqual(filtered["representable_reconstructions"], {"exact": 3773, "total": 3773})
        case = json.loads(self.request("/api/case", run=run, parent="*6+4", offset=3))
        self.assertEqual(case["test"], 64)
        self.assertEqual(case["left"]["reassigned_crossing"], {"source": 3, "target": 1})
        impossible = json.loads(self.request("/api/case", run=run, parent="*6+5", filter="sum_impossible"))
        self.assertNotIn("reassigned_crossing", impossible["right"])

    def test_bad_options_preserve_the_current_run(self):
        run = self.run_range("additiveConcatFirstReturn", 4, 4)
        for op, options in (("multiplicativeDecompose", {"trigger": "always"}),
                            ("additivePrefixDecompose", {"preset": "crossing-reassignment"}),
                            ("additivePrefixDecompose", {"preset": "project-both"}),
                            ("additiveConcatDecompose", {"preset": "mixed"}),
                            ("additiveConcatDecompose", {"strategy": ["wrap-count"] * 3}),
                            ("additivePrefixDecompose", {"trigger": "unknown"}),
                            ("additiveConcatDecompose", {"trigger": "wrong-sum"}),
                            ("additiveConcatDecompose", {"preset": "crossing-reassignment-retry-wrap-count"}),
                            ("additiveConcatDecompose", {"on_wrong_sum": "parent-projection"})):
            with self.subTest(operation=op, options=options):
                with self.assertRaises(HTTPError) as error:
                    self.run_range(op, 4, 4, ghosts=True, section_options=options)
                self.assertEqual(error.exception.code, 400)
        self.assertEqual(self.server.runs.snapshot()["id"], run)

    def test_impossible_sum_filter_and_mismatch_diagnosis(self):
        run = self.run_range("additiveConcatDecompose", 1, 7, ghosts=True,
                             section_options=dict(trigger="invalid", strategy="wrap-count"))
        query = dict(run=run, filter="sum_impossible")
        parents = json.loads(self.request("/api/parents", **query))["parents"]
        self.assertEqual(parents, [{"infon": f"*{n}+{n-1}", "count": n-1} for n in range(2, 8)])
        case = json.loads(self.request("/api/case", parent="*4+3", offset=1, **query))
        self.assertEqual((case["test"], case["sum_diagnosis"]), (19, "impossible"))
        case = json.loads(self.request("/api/case", run=run, parent="*7+5", offset=1))
        self.assertEqual((case["test"], case["sum_diagnosis"]), (102, "right"))
        self.assertEqual(case["sum_check"], {"left": 1, "right": 3, "parent": 5, "status": "incorrect"})
        cli = subprocess.check_output([sys.executable, str(HERE / "infTester.py"), "additiveConcatDecompose",
                                       "--end-size", "7", "--ghosts", "--trigger", "invalid", "--strategy", "wrap-count"])
        self.assertEqual(self.request("/api/export", run=run), cli)

    def test_each_listed_preset_runs_its_advertised_configuration(self):
        catalog = json.loads(self.request("/api/section-options"))
        for op, key, count in (("additivePrefixDecompose", "shared_first_presets", 8),
                               ("additiveConcatDecompose", "presets", 2)):
            presets = catalog[key]
            self.assertEqual(len(presets), count)
            self.assertEqual(len({json.dumps(rule, sort_keys=True) for rule in presets.values()}), count)
            for name, rule in presets.items():
                with self.subTest(operation=op, preset=name):
                    *cases, summary = run_tests(op, 1, 6, preset=name)
                    self.assertTrue(summary["ghosts"])
                    self.assertEqual(summary["section_options"], rule)
                    for case in cases:
                        self.assertEqual((case["left"]["status"], case["right"]["status"]), ("correct", "correct"))
                        if op == "additivePrefixDecompose":
                            self.assertTrue(case["reconstruction"]["frame_matches"] and case["reconstruction"]["cycles_match"])
                            self.assertEqual(case["sum_check"]["status"], "correct")
                        else:
                            fits = case["sum_check"]["parent"] <= sum(case["split"].values()) - 2
                            self.assertEqual(case["sum_check"]["status"] == "correct", fits)
                            rebuilt = case["reconstruction"]
                            self.assertEqual((rebuilt["frame"], rebuilt["cycles"]) ==
                                             (case["parent"]["frame"], case["parent"]["cycles"]), fits)


if __name__ == "__main__":
    unittest.main()
