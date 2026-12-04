import unittest
from examples.three_loop_stage4_scope_diagnostic import compare_scope, TARGETS

class ScopeDiagnosticTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(TARGETS),5)
        x=compare_scope(["a","b"],["a"],["b"])
        self.assertTrue(x["matches_union_plus_candidate"])
        self.assertFalse(x["matches_candidate"])
        self.assertEqual(x["extra_vs_candidate"],["b"])

    def test_candidate_only(self):
        x=compare_scope(["a"],["a"],["b"])
        self.assertTrue(x["matches_candidate"])
        self.assertEqual(x["missing_union_plus_candidate"],["b"])

    def test_unexpected_scope(self):
        x=compare_scope(["c"],["a"],["b"])
        self.assertFalse(x["matches_candidate"])
        self.assertFalse(x["matches_union_plus_candidate"])
        self.assertEqual(x["missing_candidate"],["a"])
        self.assertEqual(x["extra_vs_union_plus_candidate"],["c"])

    def test_overlap(self):
        x=compare_scope(["a"],["a"],["a"])
        self.assertTrue(x["matches_candidate"])
        self.assertTrue(x["matches_union_plus_candidate"])
        self.assertEqual(x["counts"]["union_plus_candidate"],1)
