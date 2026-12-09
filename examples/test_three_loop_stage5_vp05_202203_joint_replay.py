import time,unittest
from examples import three_loop_stage5_vp05_202203_joint_replay as m
class ReplayTest(unittest.TestCase):
    def test_candidate_protection(self):
        k=(0,1,0,1,0,0,1,1,0,0,0,0)
        e=m.Engine(1000003,{k},time.monotonic()+5)
        e.insert({k:1})
        self.assertEqual(e.telemetry()["candidate_relations"],1)
        self.assertEqual(e.telemetry()["rank"],0)
    def test_exact_substitution(self):
        a=(0,1,0,1,0,0,2,1,0,0,0,0)
        c=(0,1,0,1,0,0,1,1,0,0,0,0)
        pt=m.p.old.POINTS[0]
        e=m.Engine(pt[0],{c},time.monotonic()+5)
        r=m.evaluate(e,[a],lambda k:{c:m.sp.Integer(2)},pt,{c})
        self.assertEqual(r,[{"target":list(a),"candidate_only":True,"remainder":[[list(c),2]]}])
if __name__=="__main__":unittest.main()
