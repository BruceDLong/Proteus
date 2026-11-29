"""Small JSON interface to the same tester used by the CLI and localhost explorer."""
from itertools import islice
import json

from additive_sections import SectionDecomposition
from infTester import configured_operation, run_settings, run_tests, section_catalog


def catalog_json():
    return json.dumps(section_catalog())


class BrowserRun:
    def __init__(self, settings_json):
        settings = json.loads(settings_json)
        operation, start, end, ghosts = run_settings(settings)
        options = settings.get("section_options", {})
        rules = configured_operation(operation, **options)
        self.options_json = json.dumps(rules.options.record() if isinstance(rules, SectionDecomposition) else None)
        self.rows = run_tests(operation, start, end, ghosts, **options)

    def next_lines(self, count):
        # Keep each line exactly as the CLI exports it, including the final summary.
        return "\n".join(json.dumps(row) for row in islice(self.rows, count))

    def summary_json(self):
        for row in self.rows:
            if row["type"] == "summary":
                return json.dumps(row)
        raise RuntimeError("The tester ended without a summary.")
