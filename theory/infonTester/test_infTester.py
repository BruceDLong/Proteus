"""Hand-traceable checks. Run with python3 theory/infonTester/test_infTester.py."""

import unittest

import additive_decompose as additive
import multiplicative_decompose as product
from infon_ghosts import plan_ghosts
from infon_model import Infon, Singlet, make_frame
from infTester import OPERATIONS, configured_operation, run_tests
from prefix_sections import reconstruct_shared_first, sum_diagnosis

prefix = OPERATIONS["additivePrefixDecompose"]
concat = OPERATIONS["additiveConcatDecompose"]
concat_repair = OPERATIONS["additiveConcatRepairInvalid"]
concat_project = OPERATIONS["additiveConcatProjectBoth"]
first_return = OPERATIONS["additiveConcatFirstReturn"]


class SingletTests(unittest.TestCase):
    def test_required_readings_agree_with_every_feasible_pair(self):
        for a in range(1, 5):
            for b in range(1, 5):
                for target in range(a + b):
                    pairs = [(x, y) for x in range(a) for y in range(b) if x + y == target]
                    for x in range(a):
                        for y in range(b):
                            status = "correct" if (x, y) in pairs else "incorrect"
                            check = dict(left=x, right=y, parent=target, status=status)
                            if not pairs:
                                expected = "impossible"
                            elif status == "correct":
                                expected = "correct"
                            else:
                                must_change = (all(p != x for p, q in pairs), all(q != y for p, q in pairs))
                                expected = {(False, False): "ambiguous", (True, False): "left",
                                            (False, True): "right", (True, True): "both"}[must_change]
                            self.assertEqual(sum_diagnosis(check, a, b), expected)

    def test_sum_retry_uses_one_snapshot_and_keeps_the_other_child(self):
        for ghosts in (False, True):
            baseline = run_tests("additiveConcatProjectBoth", 1, 7, ghosts)
            experiment = run_tests("additiveConcatProjectBoth", 1, 7, ghosts, on_wrong_sum="wrap-count")
            for original, row in zip(baseline, experiment):
                if row["type"] == "summary":
                    break
                trace = row["sum_trigger"]
                for side in ("left", "right"):
                    if side not in trace["retried"]:
                        self.assertEqual(row[side], original[side])
                if row["test"] == 5:  # *3+1, sizes 1 and 2: only the right can supply one.
                    self.assertEqual(trace, {"before": dict(left=0, right=0, parent=1, status="incorrect"),
                                             "diagnosis": "right", "retried": ["right"]})
                    self.assertEqual(row["right"]["cycles"], [[1, 2]])
                    self.assertEqual(row["right"]["ghost_moves_needed"], [])
                    self.assertEqual(row["sum_check"]["status"], "correct")

    def test_wrong_sum_child_trigger_skips_ambiguous_impossible_and_unreadable(self):
        for armed in ("left", "right"):
            triggers = ["wrong-sum" if side == armed else "never" for side in ("left", "right")]
            rows = run_tests("additiveConcatDecompose", 1, 12, True, trigger=triggers, strategy="wrap-count")
            seen = set()
            for row in rows:
                if row["type"] == "summary":
                    break
                trace = row["sum_trigger"]
                seen.add(trace["diagnosis"])
                self.assertEqual(trace["retried"], [armed] if trace["diagnosis"] in (armed, "both") else [])
                for side in ("left", "right"):
                    self.assertEqual(row[side]["strategy_triggered"], side in trace["retried"])
            self.assertTrue({"left", "right", "ambiguous", "impossible", "invalid", "correct"} <= seen)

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

    def test_product_result_requires_matching_size_and_mixed_radix_reading(self):
        parent = Infon.from_size_value(12, 7, make_frame(12))
        left, right = product.decompose(parent, {"left": 4, "right": 3}, True)
        check = product.check_result(parent, left.infon, right.infon)
        self.assertEqual(check, {"left": 2, "right": 1, "radix": 3, "size": 12,
                                 "value": 7, "parent": 7, "status": "correct"})
        wrong_size = Infon.from_size_value(16, 7, make_frame(16))
        self.assertEqual(product.check_result(wrong_size, left.infon, right.infon)["status"], "incorrect")

    def test_prefix_shares_only_origin_and_includes_both_singleton_endpoints(self):
        for size, value in ((1, 0), (4, 0), (6, 2), (7, 5)):
            # Arbitrary labels ensure only frame position and identity affect the result.
            frame = tuple(Singlet(47 - i) for i in range(size))
            parent = Infon.from_size_value(size, value, frame)
            splits = list(prefix.splits(parent))
            self.assertEqual([s["left"] for s in splits], list(range(1, size + 1)))
            for split in splits:
                k = split["left"]
                for ghosts in (False, True):
                    left, right = (p.infon for p in prefix.decompose(parent, split, ghosts))
                    self.assertEqual(left.traversal(), parent.traversal()[:k])
                    self.assertEqual(right.traversal(), (frame[0],) + parent.traversal()[k:])
                    self.assertEqual(set(left.frame) & set(right.frame), {frame[0]})
                    if k in (1, size):
                        singleton, full = (left, right) if k == 1 else (right, left)
                        self.assertEqual(singleton.cycles, ((frame[0],),))
                        self.assertEqual(full, parent)
                    if value == 0:
                        self.assertEqual((left.getValue(), right.getValue()), (0, 0))

    def test_prefix_ghost_can_change_closures_with_no_moves(self):
        parent = Infon.from_size_value(4, 1, make_frame(4))
        split = {"left": 2, "right": 3}
        raw, right = prefix.decompose(parent, split, False)
        lifted, other = prefix.decompose(parent, split, True)
        a, b = raw.infon.frame
        self.assertEqual(raw.infon.cycles, ((a, b),))
        self.assertEqual(lifted.infon.cycles, ((a,), (b,)))
        self.assertEqual(raw.infon.frame, lifted.infon.frame)
        self.assertEqual(raw.moves_needed, ())
        self.assertEqual(other, right)
        self.assertEqual(prefix.check_sum(parent, raw.infon, right.infon)["status"], "incorrect")
        self.assertEqual(prefix.check_sum(parent, lifted.infon, right.infon)["status"], "correct")

    def test_shared_first_inverse_places_original_objects_in_separate_cycles(self):
        # Identical printed labels cannot reveal either frame slot or object identity.
        frame = tuple(Singlet(9) for _ in range(6))
        parent = Infon.from_size_value(6, 2, frame)
        for cut in prefix.splits(parent):
            left, right = (p.infon for p in prefix.decompose(parent, cut, True))
            rebuilt, left_edges, right_edges = reconstruct_shared_first(left, right)
            self.assertEqual(rebuilt.frame, frame)
            self.assertEqual(rebuilt.cycles, ((frame[0], frame[2], frame[4]), (frame[1], frame[3], frame[5])))
            self.assertEqual(len(left_edges) + len(right_edges), 2)

    def test_shared_first_inverse_compares_frame_and_cycle_boundaries_independently(self):
        for ghosts, options, expected_frame, expected_cycles in (
                (False, {}, [0, 2, 1], [[0, 1, 2]]),
                (True, dict(trigger="always", strategy="parent-projection"), [0, 1, 2], [[0], [1], [2]])):
            rows = run_tests("additivePrefixDecompose", 1, 3, ghosts, **options)
            case = next(row for row in rows if row["test"] == 10)
            check = case["reconstruction"]
            self.assertEqual((check["frame"], check["cycles"]), (expected_frame, expected_cycles))
            self.assertEqual(check["frame_matches"], expected_frame == case["parent"]["frame"])
            self.assertEqual(check["cycles_match"], expected_cycles == case["parent"]["cycles"])

    def test_concatenated_inverse_uses_both_complete_child_walks(self):
        rule = configured_operation("additiveConcatDecompose", preset="crossing-reassignment")
        # All labels are identical. Only the singlet objects distinguish slots.
        frame = tuple(Singlet(9) for _ in range(6))
        parent = Infon.from_size_value(6, 4, frame)
        left, right = (p.infon for p in rule.decompose(parent, {"left": 4, "right": 2}, True))
        rebuilt, left_edges, right_edges = rule.reconstruct(left, right)
        self.assertEqual(rebuilt.frame, frame)
        self.assertEqual(rebuilt.cycles, ((frame[0], frame[4], frame[2]), (frame[1], frame[5], frame[3])))
        self.assertEqual((len(left_edges), len(right_edges)), (3, 1))
        with self.assertRaisesRegex(ValueError, "disjoint"):
            rule.reconstruct(left, left)

    def test_concat_cuts_partition_the_actual_parent_walk(self):
        for size, value in ((1, 0), (2, 0), (6, 2), (7, 5)):
            frame = tuple(Singlet(90 - i) for i in range(size))
            parent = Infon.from_size_value(size, value, frame)
            splits = list(concat.splits(parent))
            self.assertEqual(splits, [{"left": k, "right": size - k} for k in range(1, size)])
            for split in splits:
                for ghosts in (False, True):
                    left, right = (p.infon for p in concat.decompose(parent, split, ghosts))
                    self.assertEqual(len(left.frame), split["left"])
                    self.assertEqual(len(right.frame), split["right"])
                    self.assertTrue(set(left.frame).isdisjoint(right.frame))
                    self.assertEqual(left.traversal() + right.traversal(), parent.traversal())
                    self.assertIs(right.frame[0], parent.traversal()[split["left"]])
                    if value == 0 or split["left"] == 1:
                        self.assertEqual(left.getValue(), 0)
                    if value == 0 or split["right"] == 1:
                        self.assertEqual(right.getValue(), 0)

    def test_concat_suffix_wrap_and_additional_ghost_moves(self):
        parent = Infon.from_size_value(6, 2, make_frame(6))
        a, b, c, d, e, f = parent.frame
        # The suffix begins at c. Its first inherited turn already includes
        # b at parent position 7. This wrap takes no ghost move.
        _, right = concat.decompose(parent, {"left": 1, "right": 5}, False)
        self.assertEqual(right.infon.frame, (c, d, e, f, b))
        self.assertEqual(right.moves_needed, ())
        self.assertEqual(right.infon.getValue(), 2)
        # Cut after a,c instead. The suffix now starts at e.
        split = {"left": 2, "right": 4}
        _, raw = concat.decompose(parent, split, False)
        left, repaired = concat.decompose(parent, split, True)
        self.assertEqual(raw.infon.frame, (e, f, b, d))
        self.assertIsNone(raw.infon.getValue())
        self.assertEqual(repaired.infon.frame, (e, d, b, f))
        self.assertEqual(repaired.infon.cycles, ((e, b), (d, f)))
        self.assertEqual(raw.moves_needed, repaired.moves_needed)
        self.assertEqual([(m.singlet, m.source, m.target) for m in repaired.moves_needed],
                         [(b, 7, 13), (f, 5, 17)])
        self.assertEqual(concat.check_sum(parent, left.infon, repaired.infon)["status"], "correct")

    def test_concat_repair_keeps_valid_frames_and_closures_even_when_the_sum_fails(self):
        # First cut has the singleton from case 17. The second cut has a
        # valid reading of one on each side, exceeding the parent reading.
        for value, cut, expected in ((2, 3, (2, 0)), (1, 2, (1, 1))):
            parent = Infon.from_size_value(4, value, make_frame(4))
            split = {"left": cut, "right": 4 - cut}
            inherited = concat.decompose(parent, split, False)
            children = concat_repair.decompose(parent, split, True)
            for child, raw, reading in zip(children, inherited, expected):
                self.assertEqual(child.infon, raw.infon)
                self.assertEqual(child.infon.getValue(), reading)
                self.assertEqual(child.moves_needed, ())

    def test_concat_repair_lifts_both_invalid_halves_using_their_own_origins(self):
        parent = Infon.from_size_value(8, 3, make_frame(8))
        split = {"left": 4, "right": 4}
        raw = concat_repair.decompose(parent, split, False)
        repaired = concat_repair.decompose(parent, split, True)
        expected_moves = ([(3, 11), (1, 17)], [(7, 15), (5, 21)])
        for before, after, moves in zip(raw, repaired, expected_moves):
            self.assertIsNone(before.infon.getValue())
            self.assertEqual(after.infon.getValue(), 2)
            self.assertEqual(before.infon.traversal(), after.infon.traversal())
            self.assertEqual(before.moves_needed, after.moves_needed)
            self.assertEqual([(m.source, m.target) for m in after.moves_needed], moves)
        self.assertEqual(concat_repair.check_sum(parent, repaired[0].infon, repaired[1].infon)["status"], "incorrect")

    def test_project_both_changes_valid_closures_without_moving_singlets(self):
        parent = Infon.from_size_value(4, 1, make_frame(4))
        split = {"left": 2, "right": 2}
        raw = concat_project.decompose(parent, split, False)
        projected = concat_project.decompose(parent, split, True)
        for before, after in zip(raw, projected):
            a, b = before.infon.frame
            self.assertEqual(before.infon.cycles, ((a, b),))
            self.assertEqual(after.infon.frame, (a, b))
            self.assertEqual(after.infon.cycles, ((a,), (b,)))
            self.assertEqual(after.moves_needed, ())

    def test_project_both_anchors_the_suffix_and_counts_correct_sums(self):
        parent = Infon.from_size_value(8, 3, make_frame(8))
        left, right = concat_project.decompose(parent, {"left": 4, "right": 4}, True)
        self.assertEqual(left.infon.getValue(), 1)
        e, f, g, h = parent.traversal()[4:]
        self.assertEqual(right.infon.frame, (e, f, g, h))
        self.assertEqual(right.infon.cycles, ((e, f, g, h),))
        move, = right.moves_needed
        self.assertEqual((move.singlet, move.source, move.target), (h, 5, 13))
        *_, summary = run_tests("additiveConcatProjectBoth", 6, 6, True)
        self.assertEqual(summary["sum_checks"], {"correct": 9, "incorrect": 21, "invalid": 0})
        self.assertEqual(summary["without_singleton_children"]["sum_checks"],
                         {"correct": 7, "incorrect": 11, "invalid": 0})

    def test_first_return_case_30_closes_each_section_along_the_parent_cycle(self):
        frame = make_frame(5)
        a, b, c, d, e = frame
        parent = Infon.from_size_value(5, 2, frame)  # a → c → e → b → d → a
        split = {"left": 2, "right": 3}
        for ghosts in (False, True):
            left, right = first_return.decompose(parent, split, ghosts)
            self.assertEqual(left.infon, Infon((a, c), ((a, c),)))
            self.assertEqual(right.infon, Infon((e, b, d), ((e, b, d),)))
            self.assertEqual((left.moves_needed, right.moves_needed), ((), ()))
            self.assertEqual(first_return.check_sum(parent, left.infon, right.infon),
                             {"left": 1, "right": 1, "parent": 2, "status": "correct"})
        # Two self-links display the same two labels but fail first return.
        self.assertFalse(first_return.matches(parent, split, "left", Infon((a, c), ((a,), (c,)))))

    def test_first_return_keeps_separate_parent_cycles_even_when_unreadable(self):
        frame = make_frame(6)
        a, b, c, d, e, f = frame
        parent = Infon.from_size_value(6, 2, frame)  # (a c e) (b d f)
        for ghosts in (False, True):
            left, right = first_return.decompose(parent, {"left": 2, "right": 4}, ghosts)
            self.assertEqual(left.infon.cycles, ((a, c),))
            self.assertEqual(right.infon, Infon((e, f, b, d), ((e,), (b, d, f))))
            self.assertIsNone(right.infon.getValue())
            self.assertEqual(first_return.check_sum(parent, left.infon, right.infon)["status"], "invalid")
            self.assertEqual(right.moves_needed, ())

    def test_parent_frame_crossings_case_102_uses_original_edges_and_frame_slots(self):
        # Labels run backwards to make a comparison of labels give the wrong count.
        frame = tuple(reversed(make_frame(7)))
        a, b, c, d, e, f, g = frame
        parent = Infon.from_size_value(7, 5, frame)  # a → f | d → b → g → e → c → a
        rules = configured_operation("additiveConcatDecompose", trigger="always", strategy="parent-frame-crossings")
        left, right = rules.decompose(parent, {"left": 2, "right": 5}, True)
        self.assertEqual(left.infon.getValue(), 1)
        self.assertEqual(right.infon.frame, (d, c, e, g, b))
        self.assertEqual(right.infon.cycles, ((d, b, g, e, c),))
        self.assertEqual(right.infon.getValue(), 4)
        self.assertEqual([(m.singlet, m.source, m.target) for m in right.moves_needed],
                         [(e, 4, 11), (g, 6, 13), (b, 8, 15)])

    def test_parent_frame_crossings_full_turn_reads_zero(self):
        frame = make_frame(6)
        parent = Infon.from_size_value(6, 4, frame)  # (0 4 2) (1 5 3)
        rules = configured_operation("additiveConcatDecompose", trigger="always", strategy="parent-frame-crossings")
        left, right = rules.decompose(parent, {"left": 4, "right": 2}, True)
        # Both suffix edges cross: 5 → 3 and the closing edge 3 → 1.
        self.assertEqual(right.infon.cycles, ((frame[5],), (frame[3],)))
        self.assertEqual((left.infon.getValue(), right.infon.getValue()), (2, 0))

    def test_crossing_reassignment_moves_only_the_exit_edge_in_case_64(self):
        # Reversed labels exercise frame position and singlet identity.
        frame = tuple(reversed(make_frame(6)))
        a, b, c, d, e, f = frame
        parent = Infon.from_size_value(6, 4, frame)  # (a e c) (b f d); the suffix is f, d.
        rules = configured_operation("additiveConcatDecompose", preset="crossing-reassignment")
        split = {"left": 4, "right": 2}
        left, right = rules.decompose(parent, split, True)
        self.assertEqual((left.reassigned_crossing, right.reassigned_crossing), ((d, b), (d, b)))
        self.assertEqual(left.infon.cycles, ((a, e, c, b),))
        self.assertEqual(right.infon.cycles, ((f, d),))
        self.assertEqual((left.infon.getValue(), right.infon.getValue()), (3, 1))
        preview = rules.decompose(parent, split, False)
        inherited = concat.decompose(parent, split, False)
        for planned, applied, original in zip(preview, (left, right), inherited):
            self.assertEqual(planned.infon, original.infon)
            self.assertEqual(planned.moves_needed, applied.moves_needed)
            self.assertEqual(planned.reassigned_crossing, applied.reassigned_crossing)

    def test_trigger_and_strategy_can_vary_independently(self):
        # Both inherited halves of *8+3 are invalid. Holding the trigger
        # fixed, projection and wrap-count produce different child readings.
        options = dict(closure="first-return", trigger="invalid", strategy=["parent-projection", "wrap-count"])
        for ghosts in (False, True):
            rows = run_tests("additiveConcatDecompose", 8, 8, ghosts, **options)
            row = next(r for r in rows if r["parent"]["infon"] == "*8+3" and r["split"]["left"] == 4)
            self.assertEqual(row["section_options"]["trigger"], ["invalid", "invalid"])
            for side, moves in (("left", 1), ("right", 2)):
                self.assertTrue(row[side]["strategy_triggered"])
                self.assertEqual(len(row[side]["ghost_moves_needed"]), moves)
            self.assertEqual(row["sum_check"], {"left": 1 if ghosts else None, "right": 2 if ghosts else None,
                                                "parent": 3, "status": "correct" if ghosts else "invalid"})

    def test_zero_moves_can_still_trigger_a_closure_change_on_just_one_side(self):
        for ghosts in (False, True):
            rows = run_tests("additiveConcatDecompose", 5, 5, ghosts, closure="first-return",
                             trigger=["always", "never"], strategy="parent-projection")
            row = next(r for r in rows if r["parent"]["infon"] == "*5+2" and r["split"]["left"] == 2)
            self.assertTrue(row["left"]["strategy_triggered"])
            self.assertFalse(row["right"]["strategy_triggered"])
            self.assertEqual(row["left"]["ghost_moves_needed"], [])
            self.assertEqual(row["left"]["cycles"], [[0], [2]] if ghosts else [[0, 2]])
            self.assertEqual(row["right"]["cycles"], [[4, 1, 3]])
            self.assertEqual(row["left"]["status"], "correct")

    def test_prefix_right_ghost_repairs_an_unreadable_suffix(self):
        parent = Infon.from_size_value(5, 2, make_frame(5))
        split = {"left": 2, "right": 4}
        _, raw = prefix.decompose(parent, split, False)
        left, repaired = prefix.decompose(parent, split, True)
        a, b, _, d, e = parent.frame
        self.assertIsNone(raw.infon.getValue())
        self.assertEqual(repaired.infon.frame, (a, b, e, d))
        self.assertEqual(repaired.infon.cycles, ((a, e), (b, d)))
        move, = repaired.moves_needed
        self.assertEqual(raw.moves_needed, repaired.moves_needed)
        self.assertEqual((move.singlet, move.source, move.target), (d, 3, 8))
        self.assertEqual(prefix.check_sum(parent, left.infon, repaired.infon),
                         {"left": 0, "right": 2, "parent": 2, "status": "correct"})

    def test_ghosts_count_one_move_per_identity_even_across_multiple_turns(self):
        a, b, c, d = make_frame(4)
        moves = plan_ghosts((a, b, c, d), (a, d, c, b))
        self.assertEqual([(m.singlet, m.target) for m in moves], [(c, 6), (b, 9)])

    def test_summary_includes_unsplittable_parents_and_independent_side_status(self):
        singleton, = run_tests("additiveDecompose", 1, 1)
        self.assertEqual((singleton["total_tests"], singleton["parents_without_splits"]), (0, 1))
        self.assertEqual(singleton["tests_needing_ghosts"], 0)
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

    def test_ghost_cases_count_a_split_once_even_when_both_children_move(self):
        for ghosts in (False, True):
            *cases, summary = run_tests("additiveConcatDecompose", 8, 8, ghosts)
            moved = [row for row in cases if row["left"]["ghost_moves_needed"] or row["right"]["ghost_moves_needed"]]
            self.assertEqual(summary["tests_needing_ghosts"], len(moved))
            example = next(row for row in moved if row["parent"]["infon"] == "*8+3" and row["split"]["left"] == 4)
            self.assertEqual(len(example["left"]["ghost_moves_needed"]), 1)
            self.assertEqual(len(example["right"]["ghost_moves_needed"]), 2)

    def test_stats_without_singleton_children_match_the_retained_records(self):
        for operation in OPERATIONS:
            for ghosts in (False, True):
                with self.subTest(operation=operation, ghosts=ghosts):
                    *cases, summary = run_tests(operation, 1, 8, ghosts)
                    kept = [r for r in cases if len(r["left"]["frame"]) > 1 and len(r["right"]["frame"]) > 1]
                    stats = summary["without_singleton_children"]
                    self.assertGreater(len(kept), 0)
                    self.assertLess(len(kept), len(cases))
                    self.assertEqual(stats["total_tests"], len(kept))
                    self.assertEqual(stats["tests_needing_ghosts"], sum(
                        bool(r["left"]["ghost_moves_needed"] or r["right"]["ghost_moves_needed"]) for r in kept))
                    for side in ("left", "right"):
                        counts = stats[side]
                        for status in ("correct", "incorrect", "invalid"):
                            self.assertEqual(counts[status], sum(r[side]["status"] == status for r in kept))
                        moves = [len(r[side]["ghost_moves_needed"]) for r in kept]
                        self.assertEqual(counts["tests_needing_ghosts"], sum(n > 0 for n in moves))
                        self.assertEqual(counts["ghost_operations_needed"], sum(moves))
                        self.assertEqual(counts["ghost_operations_applied"], sum(moves) if ghosts else 0)
                    check_key = "result_check" if operation == "multiplicativeDecompose" else "sum_check"
                    for status in ("correct", "incorrect", "invalid"):
                        self.assertEqual(stats[check_key + "s"][status], sum(
                            r[check_key]["status"] == status for r in kept))
                    if operation == "multiplicativeDecompose":
                        self.assertNotIn("sum_checks", stats)

    def test_two_singleton_children_exclude_the_case_only_once(self):
        case, summary = run_tests("additivePrefixDecompose", 1, 1)
        self.assertEqual((case["left"]["infon"], case["right"]["infon"]), ("*1+0", "*1+0"))
        self.assertEqual(summary["total_tests"], 1)
        filtered = summary["without_singleton_children"]
        self.assertEqual(filtered["total_tests"], 0)
        self.assertEqual((summary["exact_reconstructions"], filtered["exact_reconstructions"]), (1, 0))
        self.assertEqual(filtered["sum_checks"], {"correct": 0, "incorrect": 0, "invalid": 0})


if __name__ == "__main__":
    unittest.main()
