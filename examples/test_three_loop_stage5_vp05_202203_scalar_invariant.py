import unittest
from examples import three_loop_stage5_vp05_202203_scalar_invariant as m
class InvariantTest(unittest.TestCase):
    def test_actual_signatures(self):
        props=m.m.old.build_family_spec("VP05_full").propagators
        a=m.signature(m.s.local.TARGETS[75],props)
        c=m.signature(m.s.local.TARGETS[139],props)
        dst=m.signature(m.M201,props)
        self.assertIsNotNone(dst)
        self.assertTrue(m.equivalent(a,c))
        self.assertEqual(a["core"],dst["core"])
        self.assertEqual(a["tadpole"],dst["tadpole"])
    def test_fail_closed(self):
        a={"tadpole":["m2",1],"core":[["m2",1]]*3,"invariant":"1"}
        self.assertTrue(m.equivalent(a,dict(a)))
        self.assertFalse(m.equivalent(a,dict(a,invariant="2")))
        self.assertFalse(m.equivalent(a,dict(a,tadpole=["0",1])))
        self.assertFalse(m.equivalent(a,None))
    def test_no_numerator(self):
        props=m.m.old.build_family_spec("VP05_full").propagators
        k=list(m.s.local.TARGETS[75]);k[4]=-1
        self.assertIsNone(m.signature(k,props))
if __name__=="__main__":unittest.main()
