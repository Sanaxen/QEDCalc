import unittest
from examples.three_loop_stage5_vp05_202203_nuisance_projection import project
class ProjectionTests(unittest.TestCase):
    def test_joint_cancellation(self):
        n,r,m=(1,),(2,),(3,)
        out=project([{n:1,r:1},{n:1,m:1}],{m},{r},101)
        self.assertEqual((out["full_rank"],out["nuisance_rank"],out["residual_relation_rank"],out["candidate_relation_rank"]),(2,1,1,0))
        self.assertTrue(out["witnesses"][0]["sampled_replay"])
    def test_candidate_relation(self):
        n,m=(1,),(2,)
        out=project([{n:1},{n:1,m:1}],{m},set(),101)
        self.assertEqual(out["candidate_relation_rank"],1)
    def test_dependent(self):
        n,r=(1,),(2,)
        out=project([{n:1,r:1},{n:2,r:2}],set(),{r},101)
        self.assertEqual(out["dependent_rows"],1)
        self.assertEqual(out["residual_relation_rank"],0)
