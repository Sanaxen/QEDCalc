import unittest
from examples import three_loop_stage5_vp05_lower_evidence as m
class EvidenceTest(unittest.TestCase):
    def test_equivalent(self):
        k=m.m.BASE;j=m.m.MASTER;x=list(k);x[4]=-1;x=tuple(x)
        rules={};m.add(rules,x,{j:m.sp.S.One}, {k,j})
        m.add(rules,x,{j:m.sp.cancel((m.m.d+1)/(m.m.d+1))},{k,j})
        self.assertEqual(len(rules),1)
    def test_conflict(self):
        k=m.m.BASE;j=m.m.MASTER;x=list(k);x[4]=-1;x=tuple(x)
        rules={};m.add(rules,x,{j:m.sp.S.One},{k,j})
        with self.assertRaises(ValueError):m.add(rules,x,{j:m.sp.Integer(2)},{k,j})
    def test_candidate_relation(self):
        with self.assertRaises(ValueError):m.add({},m.m.BASE,{m.m.MASTER:m.sp.S.One},{m.m.BASE,m.m.MASTER})
    def test_outside_support(self):
        with self.assertRaises(ValueError):m.add({},m.m.BASE,{m.m.MASTER:m.sp.S.One},{m.m.BASE})
if __name__=="__main__":unittest.main()
