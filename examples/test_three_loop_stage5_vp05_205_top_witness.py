import unittest
from examples.three_loop_stage5_vp05_205_top_witness import *

M=CANDIDATE
T=(2,)+M[1:]
N=(3,)+M[1:]
L=(1,0,0,1,0,0,1,0,0,0,0,0)

class Tests(unittest.TestCase):
    def test_witness(self):
        for pt in POINTS:
            e=Top(pt,{M,T},M)
            rows=[{N:2*F.one,T:-F.one,L:F.one},{N:3*F.one,M:-F.one}]
            for i,row in enumerate(rows):
                e.insert(row,i)
            top,weights=e.normal(T,True)
            self.assertEqual(set(top),{M})
            total={}
            for i,c in weights.items():
                axpy(total,{k:e.value(v) for k,v in rows[i].items()},c,e.p)
            residual={T:1}
            axpy(residual,total,-1,e.p)
            self.assertEqual({k:v for k,v in residual.items() if sector(k)==205},top)
            self.assertIn(L,residual)
            self.assertEqual(e.solved(),1)

    def test_unresolved(self):
        e=Top(POINTS[0],{M,T},M)
        e.insert({N:F.one,T:-F.one},0)
        self.assertEqual(e.normal(T,True),({T:1},{}))
        self.assertEqual(e.solved(),0)

    def test_shared_dependency(self):
        e=Top(POINTS[0],{M,T,N},M)
        A=(4,)+M[1:]
        rows=[{A:F.one,T:-F.one},{A:F.one,N:-F.one},{N:F.one,M:-F.one}]
        for i,row in enumerate(rows):
            e.insert(row,i)
        for k in (T,N):
            top,weights=e.normal(k,True)
            residual={k:1}
            for i,c in weights.items():
                axpy(residual,{j:e.value(v) for j,v in rows[i].items()},-c,e.p)
            self.assertEqual(residual,top)
            self.assertEqual(top,{M:1})
