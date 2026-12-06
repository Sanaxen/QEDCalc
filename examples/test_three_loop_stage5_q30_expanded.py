import unittest
from examples.three_loop_stage5_q30_expanded import expanded
class ExpandedTests(unittest.TestCase):
    def fixture(self):
        old=list(range(81))
        return {"candidate_masters":old,"boundary_union":list(range(82)),
            "boundaries":[{"state":"COMPLETED","saved_audit_matches":True,"missing":[],"extra":[],"master_count":81} for _ in range(2)]+
            [{"state":"COMPLETED","saved_audit_matches":True,"missing":list(range(18)),"extra":[81],"master_count":64}]}
    def test_union(self):
        self.assertEqual(expanded(self.fixture()),list(range(82)))
    def test_incomplete(self):
        d=self.fixture();d["boundaries"][0]["state"]="STOPPED"
        with self.assertRaises(ValueError):expanded(d)
    def test_wrong_union(self):
        d=self.fixture();d["boundary_union"].pop()
        with self.assertRaises(ValueError):expanded(d)
