import unittest
from examples.three_loop_stage5_legacy_evidence_review import compare, closure, key, COUNTS, check_legacy_target_scope

class LegacyEvidenceTests(unittest.TestCase):
    def test_equal_count_is_not_equal_set(self):
        self.assertFalse(compare({"a","b"},{"a","c"})["exact_set_match"])
        self.assertEqual(compare({"a","b"},{"a","c"})["extra"],["c"])
    def test_transitive_closure(self):
        self.assertTrue(closure({"a"},{"b"},{"b":{"c"},"c":{"a"}})["structurally_closed"])
    def test_missing_and_cycle(self):
        result=closure({"a"},{"b","d"},{"b":{"c"},"c":{"b"}})
        self.assertEqual(result["unresolved"],["d"])
        self.assertFalse(result["structurally_closed"])
        self.assertTrue(result["cycles"])
    def test_zero(self):
        self.assertTrue(closure({"a"},{"b"},{"b":set()})["structurally_closed"])
    def test_legacy_mode_absent(self):
        a={"closure_target_count":2}
        m={"closure_targets":["a","b"]}
        self.assertEqual(check_legacy_target_scope(a,m,a,{"a","b"},{"a"}),{"a","b"})
    def test_legacy_mode_conflict(self):
        a={"closure_target_count":2,"closure_mode":"refined-candidate-only"}
        with self.assertRaises(ValueError):
            check_legacy_target_scope(a,{"closure_targets":["a","b"]},a,{"a","b"},{"a"})
    def test_legacy_scope_conflict(self):
        a={"closure_target_count":2}
        with self.assertRaises(ValueError):
            check_legacy_target_scope(a,{"closure_targets":["a","c"]},a,{"a","b"},{"a"})
    def test_scope(self):
        self.assertEqual(COUNTS,dict(Q01=60,Q02=17,Q05=13,Q07=25,Q08=12,Q09=17,Q10=13))
        with self.assertRaises(ValueError):key("Q01_full",[0]*11)

if __name__=="__main__":
    unittest.main()
