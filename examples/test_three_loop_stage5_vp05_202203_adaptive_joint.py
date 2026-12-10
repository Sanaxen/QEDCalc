import unittest
from examples import three_loop_stage5_vp05_202203_adaptive_joint as j
class JointTests(unittest.TestCase):
    def test_joint_cancellation(self):
        from types import SimpleNamespace
        e=SimpleNamespace(p=101,terms=0,probe_ops=0,guard=lambda row:None)
        u=(9,)*12;v=(8,)*12;r=(1,)*12;c=(0,)*12
        a=j.Auxiliary(e,{r},{c},{r})
        a.insert({u:1,v:1,r:1},0)
        a.insert({u:1,v:1,c:1},1)
        self.assertEqual(a.stats()["upper_rank"],1)
        self.assertEqual(a.stats()["rank"],2)
        self.assertEqual(set(a.relations[0]["row"]),{r,c})
    def test_shared_guard(self):
        self.assertIs(j.check_host,j.snap.f.check_host)
        self.assertIs(j.Cap,j.snap.f.Cap)
if __name__=="__main__":
    unittest.main()
