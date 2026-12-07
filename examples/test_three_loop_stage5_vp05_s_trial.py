import unittest
from copy import deepcopy
from examples import three_loop_stage5_vp05_s_trial as s

class TestDReport(unittest.TestCase):
    def setUp(self):
        self.candidate=[f"master{i}" for i in range(63)]
        self.legacy=self.candidate[:-2]+["old1","old2"]
        self.q=dict(status="VP05_D_TRIAL_SET_MATCH",family=s.F,seed="r8s5d3",
                    parent_sha256=s.SHA,full_closure_proven=False,
                    actual_masters=self.candidate[:],inputs=dict.fromkeys(s.r.INPUTS,"hash"),
                    **s.l.compare(self.candidate,self.candidate,self.legacy))
    def test_match(self):
        s.validate_d_report(self.q,self.candidate,self.legacy)
    def test_rejections(self):
        for key,value in [("seed","r8s6d2"),("parent_sha256","wrong"),
                          ("actual_masters",self.candidate[:-1]+[self.candidate[0]]),
                          ("actual_masters",self.candidate[:-1]+["extra"]),
                          ("manifest_match",False),("inputs",{}),("full_closure_proven",True)]:
            with self.subTest(key=key,value=value):
                q=deepcopy(self.q);q[key]=value
                with self.assertRaises((RuntimeError,ValueError,AssertionError)):
                    s.validate_d_report(q,self.candidate,self.legacy)

if __name__=="__main__":
    unittest.main()
