import unittest
from examples import three_loop_stage5_vp05_global_closure_preaudit as m

class PreauditTests(unittest.TestCase):
    def setUp(self):
        self.k=(1,0,0,0,0,0,0,0,0,0,0,0)
        self.t=(2,0,0,0,0,0,0,0,0,0,0,0)
        self.masters={self.k}
        self.rules={};self.labels={}
    def test_inventory(self):
        self.assertEqual(sum(m.COUNTS.values()),78)
        self.assertEqual(len(m.COUNTS),14)
    def test_exact_add(self):
        m.add(self.rules,self.labels,self.t,{self.k:m.F.one},"a",self.masters)
        m.add(self.rules,self.labels,self.t,{self.k:m.F.one},"b",self.masters)
        self.assertEqual(self.labels[self.t],["a","b"])
    def test_conflict(self):
        m.add(self.rules,self.labels,self.t,{self.k:m.F.one},"a",self.masters)
        with self.assertRaises(RuntimeError):
            m.add(self.rules,self.labels,self.t,{self.k:m.F(2)},"b",self.masters)
    def test_nonmaster_and_nonidentity(self):
        with self.assertRaises(RuntimeError):
            m.add(self.rules,self.labels,self.t,{self.t:m.F.one},"a",self.masters)
        with self.assertRaises(RuntimeError):
            m.add(self.rules,self.labels,self.k,{self.k:m.F(2)},"a",self.masters)
    def test_receipt_fails_closed(self):
        r=dict(target=self.t,certificate_complete=True,source_replay_verified=True,
            independent_exact_combination_verified=True,candidate_only=True,
            samples=[True,True],candidate_relations=[],support=1,source_count=1,
            exact_rule=[[self.k,"d/(z+1)"]])
        self.assertEqual(m.exact_result(r,self.masters)[0],self.t)
        r["independent_exact_combination_verified"]=False
        with self.assertRaises(RuntimeError):m.exact_result(r,self.masters)

if __name__=="__main__":unittest.main()
