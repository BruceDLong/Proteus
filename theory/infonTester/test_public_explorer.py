"""Check the browser's Python entry point against native tester runs."""
import json
import unittest

from browser_runner import BrowserRun, catalog_json
from infTester import run_tests


class PublicExplorerTests(unittest.TestCase):
    def test_blocks_and_summary_match_all_four_operations(self):
        for operation, options in (("additiveDecompose", {}),
                                   ("multiplicativeDecompose", {}),
                                   ("additivePrefixDecompose", {"preset": "mixed"}),
                                   ("additiveConcatDecompose", {"preset": "crossing-reassignment"})):
            for ghosts in (False, True):
                with self.subTest(operation=operation, ghosts=ghosts):
                    settings = json.dumps(dict(operation=operation, start=3, end=6, ghosts=ghosts, section_options=options))
                    expected = [json.dumps(row) for row in run_tests(operation, 3, 6, ghosts, **options)]
                    trial = BrowserRun(settings)
                    actual = []
                    while block := trial.next_lines(7):
                        actual.extend(block.splitlines())
                    self.assertEqual(actual, expected)
                    self.assertEqual(BrowserRun(settings).summary_json(), expected[-1])

    def test_catalog_and_empty_preset_run(self):
        catalog = json.loads(catalog_json())
        self.assertEqual(len(catalog["shared_first_presets"]), 8)
        self.assertEqual(len(catalog["presets"]), 2)
        settings = dict(operation="additiveConcatDecompose", start=1, end=1, ghosts=True,
                        section_options={"preset": "first-return-reassignment"})
        trial = BrowserRun(json.dumps(settings))
        self.assertEqual(json.loads(trial.options_json), catalog["presets"]["first-return-reassignment"])
        self.assertEqual(json.loads(trial.next_lines(128))["total_tests"], 0)
        self.assertEqual(trial.next_lines(128), "")
        with self.assertRaises(ValueError):
            BrowserRun(json.dumps({**settings, "end": -1}))
