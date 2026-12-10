import unittest
from examples import three_loop_stage5_vp05_202203_lower_exact as e
class ExactTests(unittest.TestCase):
    def test_trace(self):
        d=e.sp.Symbol("d")
        rows=[{3:d,2:1},{3:1,1:1}]
        clean=e.sp.cancel
        piv=e.build(rows,lambda k:k,clean,lambda v:clean(1/v),lambda:None)
        n,w=e.reduce_trace({2:e.sp.S.One},piv,lambda k:k,clean,lambda:None)
        self.assertEqual(n,{1:d})
        out={}
        for i,v in w.items():e.add(out,rows[i],-v,clean)
        self.assertEqual(out,{2:1,1:-d})
    def test_modular(self):
        p=101;clean=lambda x:x%p
        rows=[{3:2,2:1},{3:1,1:1}]
        piv=e.build(rows,lambda k:k,clean,lambda v:pow(v,-1,p),lambda:None)
        n,w=e.reduce_trace({2:1},piv,lambda k:k,clean,lambda:None)
        self.assertEqual(n,{1:2})
        out={}
        for i,v in w.items():e.add(out,rows[i],-v,clean)
        self.assertEqual(out,{2:1,1:99})
if __name__=="__main__":
    unittest.main()
