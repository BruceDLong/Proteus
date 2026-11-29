#!/usr/bin/env python3
"""Inspect one structural decomposition per JSON line, followed by a summary.

    python3 theory/infonTester/infTester.py additiveDecompose --start-size 3 --end-size 16
    python3 theory/infonTester/infTester.py additivePrefixDecompose --end-size 7 --ghosts
    python3 theory/infonTester/infTester.py additiveConcatDecompose --end-size 7 --ghosts
    python3 theory/infonTester/infTester.py additiveConcatRepairInvalid --end-size 24 --ghosts
    python3 theory/infonTester/infTester.py additiveConcatProjectBoth --end-size 24 --ghosts
    python3 theory/infonTester/infTester.py multiplicativeDecompose --end-size 12 --ghosts

Sizes are inclusive. Whole-coset splits list zero-based parent cycle indices.
Shared-first splits count the first singlet in both children. Concatenated
splits count every singlet in exactly one child. All additive modes report
how many child pairs read back to the parent value in sum_checks.correct.
Multiplicative splits give the sizes of the two phase-zero sections.
Frame and cycle entries are singlet labels local to the test's parent. Each
cycle closes back to its first entry. A ghost move counts one singlet placed
at a later occurrence in the repeated parent frame, however many turns away.
The summary counts a case once when either child needs one or more moves.
The without_singleton_children summary excludes cases where either child reads *1+0.
"""

import argparse
from dataclasses import asdict, dataclass, field
import json

import additive_concat_decompose
import additive_concat_project
import additive_concat_repair
import additive_decompose
import additive_prefix_decompose
import multiplicative_decompose
from infon_model import Infon, make_frame


OPERATIONS = {
    "additiveDecompose": additive_decompose,
    "additivePrefixDecompose": additive_prefix_decompose,
    "additiveConcatDecompose": additive_concat_decompose,
    "additiveConcatRepairInvalid": additive_concat_repair,
    "additiveConcatProjectBoth": additive_concat_project,
    "multiplicativeDecompose": multiplicative_decompose,
}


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
    left: Stats = field(default_factory=Stats)
    right: Stats = field(default_factory=Stats)
    sum_checks: dict = field(default_factory=lambda: dict(correct=0, incorrect=0, invalid=0))

    def record(self, case):
        self.total_tests += 1
        left, right = case["left"], case["right"]
        if left["ghost_moves_needed"] or right["ghost_moves_needed"]:
            self.tests_needing_ghosts += 1
        for child, stats in ((left, self.left), (right, self.right)):
            stats.record(child["status"], child["ghost_moves_needed"], case["ghosts"])
        if "sum_check" in case:
            self.sum_checks[case["sum_check"]["status"]] += 1

    def summary(self, with_sums):
        counts = asdict(self)
        if not with_sums:
            del counts["sum_checks"]
        return counts


def describe(infon):
    return {
        "infon": infon.stringify(),
        "frame": [s.label for s in infon.frame],
        "cycles": [[s.label for s in cycle] for cycle in infon.cycles],
    }


def run_tests(operation, start_size, end_size, apply_ghosts=False):
    """Yield records as each case finishes, including structurally invalid results."""
    if not 1 <= start_size <= end_size:
        raise ValueError("require 1 <= start size <= end size")
    rules = OPERATIONS[operation]
    check_sum = getattr(rules, "check_sum", None)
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
                          "ghosts": apply_ghosts, "parent": parent_record, "split": split}
                left, right = rules.decompose(parent, split, apply_ghosts)
                for side, projection in (("left", left), ("right", right)):
                    child = projection.infon
                    if not child.isValid():
                        status = "invalid"
                    elif rules.matches(parent, split, side, child):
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
                if check_sum is not None:
                    record["sum_check"] = check_sum(parent, left.infon, right.infon)
                all_cases.record(record)
                # Compare the whole child's structural reading. A self-link
                # inside a larger infon can also occur in a retained case.
                if record["left"]["infon"] != "*1+0" and record["right"]["infon"] != "*1+0":
                    without_singletons.record(record)
                yield record
            if all_cases.total_tests == before:
                parents_without_splits += 1
    with_sums = check_sum is not None
    yield {"type": "summary", "operation": operation, "ghosts": apply_ghosts,
           "start_size": start_size, "end_size": end_size, "parents_without_splits": parents_without_splits,
           **all_cases.summary(with_sums), "without_singleton_children": without_singletons.summary(with_sums)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("operation", choices=OPERATIONS)
    parser.add_argument("--start-size", type=int, default=1)
    parser.add_argument("--end-size", type=int, required=True)
    parser.add_argument("--ghosts", action=argparse.BooleanOptionalAction, default=False,
                        help="apply the reported forward ghost moves (default: off)")
    args = parser.parse_args()
    if not 1 <= args.start_size <= args.end_size:
        parser.error("require 1 <= start size <= end size")
    for record in run_tests(args.operation, args.start_size, args.end_size, args.ghosts):
        print(json.dumps(record))


if __name__ == "__main__":
    main()
