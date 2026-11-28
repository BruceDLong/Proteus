"""Hand-traceable checks for the singlet tester. Run with python3 theory/test_infTester.py."""

import unittest

import additive_decompose as additive
import multiplicative_decompose as product
from infon_ghosts import plan_ghosts
from infon_model import Infon, Singlet, make_frame
from infTester import run_tests


class SingletTests(unittest.TestCase):
    def test_zero_one_and_two_have_distinct_links(self):
        frame = make_frame(4)
        a, b, c, d = frame
        for value, cycles in enumerate((((a,), (b,), (c,), (d,)), ((a, b, c, d),),
                                        ((a, c), (b, d)), ((a, d, c, b),))):
            infon = Infon.from_size_value(4, value, frame)
            self.assertEqual(infon.cycles, cycles)
            self.assertEqual(infon.getValue(), value)
            self.assertTrue(infon.isValid())

    def test_malformed_views_do_not_report_a_value(self):
        frame = make_frame(4)
        a, b, c, d = frame
        for cycles in ((), ((),), ((a, b, c),), ((a, b), (a, d)),
                       ((a, b, c, Singlet(d.label)),), ((a, b, d, c),),
                       ((a, c), (d, b)), ((b, d), (a, c))):
            with self.subTest(cycles=cycles):
                infon = Infon(frame, cycles)
                self.assertFalse(infon.isValid())
                self.assertIsNone(infon.getValue())
                self.assertEqual(infon.stringify(), "*4+INVALID")

    def test_four_cosets_have_fourteen_allocations_with_inherited_links(self):
        p = Infon.from_size_value(12, 8, make_frame(12))
        cases = list(additive.splits(p))
        self.assertEqual(len({case["left"] for case in cases}), 14)
        for split in cases:
            self.assertIn({"left": split["right"], "right": split["left"]}, cases)
        split = {"left": (0, 1, 2), "right": (3,)}
        left, right = additive.decompose(p, split, False)
        self.assertEqual((left.infon.stringify(), right.infon.stringify()), ("*9+6", "*3+2"))
        self.assertEqual(right.infon.cycles, ((p.frame[3], p.frame[11], p.frame[7]),))
        self.assertEqual(right.infon.frame, (p.frame[3], p.frame[7], p.frame[11]))
        self.assertFalse(left.moves_needed or right.moves_needed)
        self.assertTrue(additive.matches(p, split, "right", right.infon))
        # Same frame and a valid reading, but the return edge is different.
        wrong = Infon.from_size_value(3, 1, right.infon.frame)
        self.assertFalse(additive.matches(p, split, "right", wrong))

    def test_product_ghost_preserves_references_and_counts_when_disabled(self):
        for size, raw_label in ((6, "*3+2"), (8, "*4+INVALID")):
            p = Infon.from_size_value(size, 3, make_frame(size))
            split = {"left": size // 2, "right": 2}
            raw, right = product.decompose(p, split, False)
            lifted, other = product.decompose(p, split, True)
            self.assertEqual(raw.infon.stringify(), raw_label)
            self.assertEqual(lifted.infon.getValue(), 1)
            self.assertEqual(right.infon.getValue(), 1)
            self.assertEqual(right, other)
            self.assertEqual(raw.moves_needed, lifted.moves_needed)
            move, = lifted.moves_needed
            self.assertIs(move.singlet, p.frame[1])
            self.assertEqual((move.source, move.target), (1, size + 1))
            self.assertEqual(raw.infon.cycles, lifted.infon.cycles)
            self.assertIs(lifted.infon.frame[-1], p.frame[1])

    def test_ghosts_count_one_move_per_identity_even_across_multiple_turns(self):
        a, b, c, d = make_frame(4)
        moves = plan_ghosts((a, b, c, d), (a, d, c, b))
        self.assertEqual([(m.singlet, m.target) for m in moves], [(c, 6), (b, 9)])

    def test_summary_includes_unsplittable_parents_and_independent_side_status(self):
        singleton, = run_tests("additiveDecompose", 1, 1)
        self.assertEqual((singleton["total_tests"], singleton["parents_without_splits"]), (0, 1))
        for ghosts in (False, True):
            *cases, summary = run_tests("multiplicativeDecompose", 6, 8, ghosts)
            for side in ("left", "right"):
                stats = summary[side]
                for status in ("correct", "incorrect", "invalid"):
                    self.assertEqual(stats[status], sum(r[side]["status"] == status for r in cases))
                needed = sum(len(r[side]["ghost_moves_needed"]) for r in cases)
                self.assertEqual(stats["ghost_operations_needed"], needed)
                self.assertEqual(stats["ghost_operations_applied"], needed if ghosts else 0)
            self.assertEqual(summary["total_tests"], len(cases))
            if not ghosts:
                self.assertGreater(summary["left"]["incorrect"], 0)
                self.assertGreater(summary["left"]["invalid"], 0)


if __name__ == "__main__":
    unittest.main()
