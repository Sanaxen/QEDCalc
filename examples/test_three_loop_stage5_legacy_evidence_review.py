import unittest
from examples.three_loop_stage5_legacy_evidence_review import compare, closure, key, COUNTS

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
    def test_scope(self):
        self.assertEqual(COUNTS,dict(Q01=60,Q02=17,Q05=13,Q07=25,Q08=12,Q09=17,Q10=13))
        with self.assertRaises(ValueError):key("Q01_full",[0]*11)

if __name__=="__main__":
    unittest.main()
