#!/usr/bin/env python3
"""Inspect one structural decomposition per JSON line, followed by a summary.

    python3 theory/infonTester/infTester.py additiveDecompose --start-size 3 --end-size 16
    python3 theory/infonTester/infTester.py additivePrefixDecompose --end-size 7 --ghosts
    python3 theory/infonTester/infTester.py additiveConcatDecompose --end-size 7 --ghosts
    python3 theory/infonTester/infTester.py multiplicativeDecompose --end-size 12 --ghosts

Sizes are inclusive. Whole-coset splits list zero-based parent cycle indices.
Shared-first splits count the first singlet in both children. Concatenated
splits count every singlet in exactly one child. Both report a sum check.
Multiplicative splits give the sizes of the two phase-zero sections.
Frame and cycle entries are singlet labels local to the test's parent. Each
cycle closes back to its first entry. A ghost move counts one singlet placed
at a later occurrence in the repeated parent frame, however many turns away.
The summary counts a case once when either child needs one or more moves.
"""

import argparse
from dataclasses import asdict, dataclass
import json

import additive_concat_decompose
import additive_decompose
import additive_prefix_decompose
import multiplicative_decompose
from infon_model import Infon, make_frame


OPERATIONS = {
    "additiveDecompose": additive_decompose,
    "additivePrefixDecompose": additive_prefix_decompose,
    "additiveConcatDecompose": additive_concat_decompose,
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
    stats = {"left": Stats(), "right": Stats()}
    sum_checks = {"correct": 0, "incorrect": 0, "invalid": 0}
    total = parents_without_splits = 0
    tests_needing_ghosts = 0
    for size in range(start_size, end_size + 1):
        frame = make_frame(size)
        for value in range(size):
            parent = Infon.from_size_value(size, value, frame)
            parent_record = describe(parent)
            before = total
            for split in rules.splits(parent):
                total += 1
                record = {"type": "test", "test": total, "operation": operation,
                          "ghosts": apply_ghosts, "parent": parent_record, "split": split}
                left, right = rules.decompose(parent, split, apply_ghosts)
                if left.moves_needed or right.moves_needed:
                    tests_needing_ghosts += 1
                for side, projection in (("left", left), ("right", right)):
                    child = projection.infon
                    if not child.isValid():
                        status = "invalid"
                    elif rules.matches(parent, split, side, child):
                        status = "correct"
                    else:
                        status = "incorrect"
                    moves = projection.moves_needed
                    stats[side].record(status, moves, apply_ghosts)
                    record[side] = {
                        **describe(child), "status": status,
                        "ghost_moves_needed": [
                            {"singlet": m.singlet.label, "from": m.source, "to": m.target}
                            for m in moves
                        ],
                    }
                if check_sum is not None:
                    check = check_sum(parent, left.infon, right.infon)
                    record["sum_check"] = check
                    sum_checks[check["status"]] += 1
                yield record
            if total == before:
                parents_without_splits += 1
    summary = {"type": "summary", "operation": operation, "ghosts": apply_ghosts,
               "start_size": start_size, "end_size": end_size, "total_tests": total,
               "parents_without_splits": parents_without_splits,
               "left": asdict(stats["left"]), "right": asdict(stats["right"])}
    if check_sum is not None:
        summary["sum_checks"] = sum_checks
    summary["tests_needing_ghosts"] = tests_needing_ghosts
    yield summary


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
