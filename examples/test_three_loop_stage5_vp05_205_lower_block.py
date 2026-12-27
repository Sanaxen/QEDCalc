import unittest
from examples.three_loop_stage5_vp05_205_lower_block import *
M=(1,0,1,1,0,0,1,0,0,0,0,0)
T=(2,)+M[1:]
N=(3,)+M[1:]
L=(1,0,0,1,0,0,1,0,0,0,0)

class Tests(unittest.TestCase):
    def test_seeds(self):
        for s in SECTORS:
            ks=list(seeds(s,5,2))
            self.assertEqual(len(set(ks)),225)
            self.assertTrue(all(sector(k)==s and sum(max(v,0) for v in k)<=5 for k in ks))
    def test_weighted_witness(self):
        for pt in POINTS:
            e=Block(pt,77,{T},{M})
            rows=[{N:F.one,T:-F.one,L:F.one},{N:F.one,M:-F.one}]
            for idx,row in enumerate(rows):e.insert(row,idx)
            start={T:3,L:2}
            top,weights=e.form(start,True)
            result=dict(start)
            for idx,c in weights.items():axpy(result,{k:e.value(v) for k,v in rows[idx].items()},-c,e.p)
            self.assertEqual({k:v for k,v in result.items() if sector(k)==77},top)
            self.assertEqual(top,{M:3})
            self.assertEqual(result[L],5)
    def test_preserve_unknown(self):
        e=Block(POINTS[0],77,{T},{M})
        self.assertEqual(e.form({T:2,L:4},True),({T:2},{}))
