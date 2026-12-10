import unittest
from types import SimpleNamespace
from examples import three_loop_stage5_vp05_202203_dot_screen as d

class DotScreenTests(unittest.TestCase):
    def test_auxiliary_normal_read_only(self):
        e=SimpleNamespace(p=101,terms=0,probe_ops=0,guard=lambda row:None)
        a=d.Auxiliary(e,{(1,),(2,)},{(0,)},{(2,)})
        a.piv={(4,):{(4,):1,(3,):2,(2,):3},(3,):{(3,):1,(1,):4}}
        a.terms=5
        before={k:dict(v) for k,v in a.piv.items()}
        row={(5,):1,(4,):2,(0,):7}
        self.assertEqual(d.auxiliary_normal(row,a),{(5,):1,(2,):95,(1,):16,(0,):7})
        self.assertEqual(a.piv,before)
        self.assertEqual(row,{(5,):1,(4,):2,(0,):7})
        self.assertEqual(e.probe_ops,5)
    def test_score(self):
        self.assertEqual(d.screen_score([{(1,):1,(3,):2},{(1,):2}],{(1,):5},{(0,)}),(1,1,-5,3))

if __name__=="__main__":
    unittest.main()
