import unittest
from examples import three_loop_stage5_vp05_boundary_review as m

class BoundaryReviewTest(unittest.TestCase):
    def test_analytic_is_not_retention(self):
        self.assertEqual(m.classify("r8s6d2",False,True,False),"ANALYTIC_SAMPLE_REPLAY_NOT_RETENTION")
    def test_historical_not_full(self):
        self.assertEqual(m.classify("r9s5d2",True,True,False),"HISTORICAL_LOCAL_EVIDENCE")
    def test_full_seed_evidence(self):
        self.assertEqual(m.classify("r8s5d3",False,False,True),"FULL_SEED_SET_MATCH")
    def test_unresolved(self):
        self.assertEqual(m.classify("r8s6d2",False,False,False),"LOCAL_EVIDENCE_GAP")

if __name__=="__main__":unittest.main()
