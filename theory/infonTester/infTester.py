#!/usr/bin/env python3
"""Inspect one structural decomposition per JSON line, followed by a summary.

    python3 theory/infonTester/infTester.py additiveDecompose --start-size 3 --end-size 16
    python3 theory/infonTester/infTester.py additivePrefixDecompose --end-size 7 --ghosts
    python3 theory/infonTester/infTester.py additivePrefixDecompose --end-size 24 --preset section-crossings-both
    python3 theory/infonTester/infTester.py additiveConcatDecompose --end-size 7 --ghosts
    python3 theory/infonTester/infTester.py additiveConcatDecompose --end-size 24 --preset first-return-reassignment
    python3 theory/infonTester/infTester.py additiveConcatDecompose --end-size 24 --ghosts --preset crossing-reassignment
    python3 theory/infonTester/infTester.py additiveConcatDecompose --end-size 24 --trigger invalid --strategy parent-projection --ghosts
    python3 theory/infonTester/infTester.py multiplicativeDecompose --end-size 12 --ghosts

Sizes are inclusive. Whole-coset splits list zero-based parent cycle indices.
Shared-first splits count the first singlet in both children. Concatenated
splits count every singlet in exactly one child. All additive modes report
how many child pairs read back to the parent value in sum_checks.correct.
Shared-first and concatenated summaries count exact_reconstructions when both
the rebuilt frame and ordered value cycles match. Concatenated summaries also
give exact and total counts for cuts whose child sizes can represent the sum.
Multiplicative splits give the sizes of the two phase-zero sections.
result_checks.correct counts pairs that reconstruct both the parent's size
and its reading (left reading times right size plus right reading).
Frame and cycle entries are singlet labels local to the test's parent. Each
cycle closes back to its first entry. A ghost move counts one singlet placed
at a later occurrence in the repeated parent frame, however many turns away.
The summary counts a case once when either child needs one or more moves.
The without_singleton_children summary excludes cases where either child reads *1+0.
"""

import argparse
from dataclasses import asdict, dataclass, field
import json

import additive_decompose
import multiplicative_decompose
from additive_sections import (CLOSURES, CONCAT_PRESETS, SHARED_FIRST_PRESETS, STRATEGIES, TRIGGERS,
                               SectionDecomposition, SectionOptions, section_options)
from infon_model import Infon, make_frame
from prefix_sections import sum_diagnosis


OPERATIONS = {
    "additiveDecompose": additive_decompose,
    "multiplicativeDecompose": multiplicative_decompose,
    "additivePrefixDecompose": SectionDecomposition(True, SHARED_FIRST_PRESETS["mixed"]),
    "additiveConcatDecompose": SectionDecomposition(False, SectionOptions()),
    # Historical operation names still reproduce earlier CLI runs and saved sessions.
    "additiveConcatRepairInvalid": SectionDecomposition(False, SectionOptions(
        trigger=("invalid", "invalid"), strategy=("wrap-count", "wrap-count"))),
    "additiveConcatProjectBoth": SectionDecomposition(False, SectionOptions(
        trigger=("always", "always"), strategy=("parent-projection", "parent-projection"))),
    "additiveConcatFirstReturn": SectionDecomposition(False, SectionOptions(
        closure="first-return", trigger=("never", "never"))),
}


def run_settings(args):
    op, start, end, ghosts = (args.get(k) for k in ("operation", "start", "end", "ghosts"))
    if (op not in OPERATIONS or type(start) is not int or type(end) is not int
            or not 1 <= start <= end or type(ghosts) is not bool):
        raise ValueError("Choose an operation and whole sizes with 1 ≤ start ≤ end.")
    return op, start, end, ghosts


def section_catalog():
    return {"presets": {name: rule.record() for name, rule in CONCAT_PRESETS.items()},
            "shared_first_presets": {name: rule.record() for name, rule in SHARED_FIRST_PRESETS.items()},
            "operations": {name: rule.options.record() for name, rule in OPERATIONS.items()
                           if isinstance(rule, SectionDecomposition)}}


def configured_operation(operation, *, preset=None, closure=None, trigger=None, strategy=None):
    rules = OPERATIONS[operation]
    if isinstance(rules, SectionDecomposition):
        presets = SHARED_FIRST_PRESETS if rules.shared_first else CONCAT_PRESETS
        if preset is not None and preset not in presets:
            raise ValueError(f"Unknown preset for {operation}. Choose from {', '.join(presets)}.")
        default = rules.options if preset is None else presets[preset]
        options = section_options(default, closure=closure, trigger=trigger, strategy=strategy)
        return SectionDecomposition(rules.shared_first, options)
    if any(option is not None for option in (preset, closure, trigger, strategy)):
        raise ValueError("Section options apply only to shared-first and concatenated summands.")
    return rules


@dataclass
class Stats:
    correct: int = 0
    incorrect: int = 0
    invalid: int = 0
    tests_needing_ghosts: int = 0
    ghost_operations_needed: int = 0
    ghost_operations_applied: int = 0

    def record(self, status, moves, apply_ghosts):
        if status == "correct":
            self.correct += 1
        elif status == "incorrect":
            self.incorrect += 1
        else:
            self.invalid += 1
        if moves:
            self.tests_needing_ghosts += 1
            self.ghost_operations_needed += len(moves)
            if apply_ghosts:
                self.ghost_operations_applied += len(moves)


@dataclass
class CaseStats:
    total_tests: int = 0
    tests_needing_ghosts: int = 0
    exact_reconstructions: int = 0
    representable_reconstructions: dict = field(default_factory=lambda: dict(exact=0, total=0))
    left: Stats = field(default_factory=Stats)
    right: Stats = field(default_factory=Stats)
    checks: dict = field(default_factory=lambda: dict(correct=0, incorrect=0, invalid=0))

    def record(self, case, check_key):
        self.total_tests += 1
        left, right = case["left"], case["right"]
        if left["ghost_moves_needed"] or right["ghost_moves_needed"]:
            self.tests_needing_ghosts += 1
        for child, stats in ((left, self.left), (right, self.right)):
            stats.record(child["status"], child["ghost_moves_needed"], case["ghosts"])
        if check_key in case:
            self.checks[case[check_key]["status"]] += 1
        rebuilt = case.get("reconstruction")
        if rebuilt:
            exact = rebuilt["frame_matches"] and rebuilt["cycles_match"]
            self.exact_reconstructions += exact
            # The size bound is checked even when a child is unreadable or its sum is wrong.
            if case["sum_diagnosis"] != "impossible":
                self.representable_reconstructions["total"] += 1
                self.representable_reconstructions["exact"] += exact

    def summary(self, check_key, section):
        counts = asdict(self)
        if section is None:
            del counts["exact_reconstructions"]
        if section is None or section.shared_first:
            del counts["representable_reconstructions"]
        checks = counts.pop("checks")
        if check_key:
            counts[check_key + "s"] = checks
        return counts


def describe(infon):
    return {
        "infon": infon.stringify(),
        "frame": [s.label for s in infon.frame],
        "cycles": [[s.label for s in cycle] for cycle in infon.cycles],
    }


def run_tests(operation, start_size, end_size, apply_ghosts=None, **options):
    """Yield records as each case finishes, including structurally invalid results."""
    if not 1 <= start_size <= end_size:
        raise ValueError("require 1 <= start size <= end size")
    rules = configured_operation(operation, **options)
    section = rules if isinstance(rules, SectionDecomposition) else None
    if apply_ghosts is None:
        apply_ghosts = options.get("preset") is not None
    settings = {"section_options": section.options.record()} if section else {}
    if hasattr(rules, "check_result"):
        check_key, check_pair = "result_check", rules.check_result
    else:
        check_pair = getattr(rules, "check_sum", None)
        check_key = "sum_check" if check_pair else None
    all_cases = CaseStats()
    without_singletons = CaseStats()
    parents_without_splits = 0
    for size in range(start_size, end_size + 1):
        frame = make_frame(size)
        for value in range(size):
            parent = Infon.from_size_value(size, value, frame)
            parent_record = describe(parent)
            before = all_cases.total_tests
            for split in rules.splits(parent):
                record = {"type": "test", "test": all_cases.total_tests + 1, "operation": operation,
                          "ghosts": apply_ghosts, **settings, "parent": parent_record, "split": split}
                left, right = rules.decompose(parent, split, apply_ghosts)
                for side, projection in (("left", left), ("right", right)):
                    child = projection.infon
                    match_options = {"strategy_applied": True} if projection.strategy_triggered and apply_ghosts else {}
                    if not child.isValid():
                        status = "invalid"
                    elif rules.matches(parent, split, side, child, **match_options):
                        status = "correct"
                    else:
                        status = "incorrect"
                    moves = projection.moves_needed
                    record[side] = {
                        **describe(child), "status": status,
                        "ghost_moves_needed": [
                            {"singlet": m.singlet.label, "from": m.source, "to": m.target}
                            for m in moves
                        ],
                    }
                    if projection.strategy_triggered is not None:
                        record[side]["strategy_triggered"] = projection.strategy_triggered
                    if projection.reassigned_crossing is not None:
                        source, target = projection.reassigned_crossing
                        record[side]["reassigned_crossing"] = {"source": source.label, "target": target.label}
                if section:
                    rebuilt, left_edges, right_edges = section.reconstruct(left.infon, right.infon)
                    record["reconstruction"] = {
                        **describe(rebuilt),
                        "backward_links": {side: [[s.label, t.label] for s, t in edges.items()]
                                           for side, edges in (("left", left_edges), ("right", right_edges))},
                        "frame_matches": rebuilt.frame == parent.frame,
                        "cycles_match": rebuilt.cycles == parent.cycles,
                    }
                if check_pair is not None:
                    record[check_key] = check_pair(parent, left.infon, right.infon)
                if check_key == "sum_check":
                    record["sum_diagnosis"] = sum_diagnosis(record[check_key], len(left.infon.frame), len(right.infon.frame))
                all_cases.record(record, check_key)
                # Compare the whole child's structural reading. A self-link
                # inside a larger infon can also occur in a retained case.
                if record["left"]["infon"] != "*1+0" and record["right"]["infon"] != "*1+0":
                    without_singletons.record(record, check_key)
                yield record
            if all_cases.total_tests == before:
                parents_without_splits += 1
    yield {"type": "summary", "operation": operation, "ghosts": apply_ghosts, **settings,
           "start_size": start_size, "end_size": end_size, "parents_without_splits": parents_without_splits,
           **all_cases.summary(check_key, section),
           "without_singleton_children": without_singletons.summary(check_key, section)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("operation", choices=OPERATIONS)
    parser.add_argument("--start-size", type=int, default=1)
    parser.add_argument("--end-size", type=int, required=True)
    parser.add_argument("--summary-only", action="store_true", help="run every case and print only the final summary")
    parser.add_argument("--ghosts", action=argparse.BooleanOptionalAction,
                        help="apply ghost moves (on by default when a preset is selected)")
    parser.add_argument("--preset", choices=sorted(SHARED_FIRST_PRESETS.keys() | CONCAT_PRESETS.keys()),
                        help="choose a named configuration for the selected additive operation")
    parser.add_argument("--closure", choices=CLOSURES, help="initial cycle closure on the inherited frame")
    parser.add_argument("--trigger", choices=TRIGGERS, nargs="+", help="when to plan, one choice or LEFT RIGHT")
    parser.add_argument("--strategy", choices=STRATEGIES, nargs="+", help="how to choose links and frame, one choice or LEFT RIGHT")
    args = parser.parse_args()
    if not 1 <= args.start_size <= args.end_size:
        parser.error("require 1 <= start size <= end size")
    options = dict(preset=args.preset, closure=args.closure, trigger=args.trigger, strategy=args.strategy)
    try:
        for record in run_tests(args.operation, args.start_size, args.end_size, args.ghosts, **options):
            if not args.summary_only or record["type"] == "summary":
                print(json.dumps(record))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
