import unittest
from types import SimpleNamespace
from examples import three_loop_stage5_vp05_202203_d4_frontier as j
class FrontierTests(unittest.TestCase):
    def test_free_column_normal(self):
        e=SimpleNamespace(p=101,terms=0,probe_ops=0,guard=lambda row:None)
        u=(9,)*12;v=(8,)*12;w=(7,)*12;r=(1,)*12;c=(0,)*12
        a=j.Auxiliary(e,{r},{c},{r})
        a.insert({u:1,v:2,r:1},0)
        a.insert({v:1,w:3,c:1},1)
        before={k:dict(row) for k,row in a.piv.items()}
        self.assertEqual(j.auxiliary_normal({u:1},a),{w:6,c:2,r:100})
        self.assertEqual(a.piv,before)
    def test_shared_guard(self):
        self.assertIs(j.check_host,j.snap.f.check_host)
        self.assertIs(j.Cap,j.snap.f.Cap)
if __name__=="__main__":
    unittest.main()
