import unittest
from examples.three_loop_stage5_vp05_205_probe import (
    CANDIDATE as M, F, lower_map, project, screen, sector,
)

T = (2,) + M[1:]
L = (1,0,0,1,0,0,1,0,0,0,0,0)
P = (1000003,7,17)


class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual((sector(M), sector(L)), (205,73))

    def test_unknown_preserved(self):
        used = {}
        normal = lower_map({M}, {}, lambda k: ("other", None), used)
        row = {T:F.one, L:F.one, M:F.one}
        self.assertEqual(project(row, normal), row)
        self.assertEqual(used[L][0], "unresolved")
        self.assertFalse(screen([row], {T,M}, {M}, P)["candidate_only_count"])

    def test_parent_cancellation(self):
        normal = lower_map({M}, {L:{M:-F.one}}, None, {})
        self.assertEqual(project({L:F.one, M:F.one}, normal), {})

    def test_protected_relation(self):
        result = screen([{M:F.one}], {T,M}, {M}, P)
        self.assertEqual(result["candidate_relations"], [[(M,1)]])
        self.assertEqual(result["nonmaster_pivots"], 0)

    def test_elimination(self):
        rows = [{T:F.one,L:-F.one}, {L:F.one,M:-F.one}]
        for order in (rows, rows[::-1]):
            result = screen(order, {T,M}, {M}, P)
            self.assertEqual(result["candidate_only_count"], 1)
            self.assertEqual(result["targets"][0]["remainder"], [(M,1)])

    def test_point_order(self):
        d,z = F.gens
        result = screen([{T:F.one,M:-(d+2*z)}], {T,M}, {M}, P)
        self.assertEqual(result["targets"][0]["remainder"], [(M,41)])
