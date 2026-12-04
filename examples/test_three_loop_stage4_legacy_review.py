import unittest
from examples.three_loop_stage4_legacy_review import infer_scope, TARGETS, MASTERS, FIREFLY

class LegacyReviewTests(unittest.TestCase):
    def test_scope_counts(self):
        self.assertEqual((len(TARGETS),len(MASTERS),len(FIREFLY)),(18,12,5))

    def test_legacy_union(self):
        self.assertEqual(infer_scope({"closure_target_count":3},
            {"closure_targets":["a","b","c"],"closure_target_count":3},
            {}, {"a"}, {"b","c"})[0],"union-plus-candidate")

    def test_refined(self):
        self.assertEqual(infer_scope({"closure_target_count":1},
            {"closure_targets":["a"],"closure_target_count":1},
            {"stage":"master_basis_candidate_refinement"}, {"a"}, {"b"})[0],
            "refined-candidate-only")

    def test_wrong_scope_rejected(self):
        with self.assertRaises(ValueError):
            infer_scope({"closure_target_count":1},
                {"closure_targets":["a"],"closure_target_count":1},
                {}, {"a"}, {"b"})

    def test_conflicting_mode_rejected(self):
        with self.assertRaises(ValueError):
            infer_scope({"closure_target_count":2,"closure_mode":"refined-candidate-only"},
                {"closure_targets":["a","b"],"closure_target_count":2},
                {}, {"a"}, {"b"})

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            infer_scope({"closure_target_count":2},
                {"closure_targets":["a","a"],"closure_target_count":2},
                {}, {"a"}, {"a"})

    def test_historical_refined_full_union(self):
        a = {"closure_target_count": 2}
        m = {"closure_target_count": 2, "closure_targets": ["a", "b"]}
        u = {"stage": "master_basis_candidate_refinement"}
        self.assertEqual(infer_scope(a, m, u, {"a"}, {"a", "b"})[0],
                         "historical-refined-union-plus-candidate")

    def test_historical_full_union_rejects_partial_union(self):
        a = {"closure_target_count": 2}
        m = {"closure_target_count": 2, "closure_targets": ["a", "b"]}
        u = {"stage": "master_basis_candidate_refinement"}
        with self.assertRaises(ValueError):
            infer_scope(a, m, u, {"a"}, {"a", "b", "c"})

    def test_historical_full_union_rejects_explicit_candidate_mode(self):
        a = {"closure_target_count": 2, "closure_mode": "refined-candidate-only"}
        m = {"closure_target_count": 2, "closure_targets": ["a", "b"]}
        u = {"stage": "master_basis_candidate_refinement"}
        with self.assertRaises(ValueError):
            infer_scope(a, m, u, {"a"}, {"a", "b"})
