import unittest
from examples import three_loop_stage5_vp05_parent204_shell10 as m

class TestQuotient(unittest.TestCase):
    def test_joint_elimination(self):
        r,x,y,c=(1,),(2,),(3,),(4,)
        q=m.Quotient(101,{r},{c},lambda:None)
        q.insert({r:1,x:2,y:3,c:4})
        self.assertNotIn(r,q.piv)
        q.insert({r:2,x:4,y:1,c:5})
        self.assertNotIn(r,q.piv)
        q.insert({r:3,x:1,y:2,c:6})
        self.assertEqual(q.metrics()["residual_relation_rank"],1)
        self.assertEqual(set(q.normal({r:1})),{c})
        self.assertEqual(q.candidate_relations,0)
    def test_no_false_progress(self):
        r,x,c=(1,),(2,),(3,)
        q=m.Quotient(101,{r},{c},lambda:None)
        q.insert({r:1,x:1,c:1})
        self.assertEqual(q.normal({r:1}),{r:1})
        self.assertEqual(q.metrics()["residual_relation_rank"],0)
        q.insert({c:1})
        self.assertEqual(q.candidate_relations,1)
    def test_dependent(self):
        r,x=(1,),(2,)
        q=m.Quotient(101,{r},set(),lambda:None)
        q.insert({r:1,x:1})
        q.insert({r:2,x:2})
        self.assertEqual(len(q.piv),1)
    def test_bounds(self):
        self.assertEqual(m.MAX_PROBES,192)
        self.assertNotEqual(m.ROOT,m.prior.ROOT)
