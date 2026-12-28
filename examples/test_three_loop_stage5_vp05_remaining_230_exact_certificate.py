import unittest
from examples.three_loop_stage5_vp05_remaining_230_exact_certificate import *

class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(TARGETS),2)
        self.assertTrue(all(sector(k)==230 for k in TARGETS))
    def test_substitute(self):
        k,j,m=TARGETS[0],TARGETS[1],(0,)*12
        self.assertEqual(substitute({k:F.one},{k:{j:F.one}},{j:{m:F.one}}),{m:F.one})
    def test_external(self):
        z=sp.Symbol("z");g=sp.Matrix([[1,-z/2],[-z/2,z]])
        v=[(1,0,0,0,0),(0,1,0,0,0),(0,0,1,0,0),(1,0,0,1,0),(1,0,0,1,1)]+[(0,)*5]*7
        k=(1,1,1,2,0)+(0,)*7;j=(1,1,1,0,2)+(0,)*7
        known={j:{j:F.one}}
        rec=dict(key=k,external=[[1,1],[0,-1]],mapping=[[1,0,0,0,0],[0,1,0,0,0],[0,0,1,0,0]],
                 matched_lines=[[0,0,1],[1,1,1],[2,2,1],[3,4,1]],transformed=encode({j:F.one}),projected=encode({j:F.one}))
        self.assertEqual(verify_external(rec,v,[1]*12,g,known,{j}),(k,known[j]))
        rec["external"]=[[1,1],[0,1]]
        with self.assertRaises(RuntimeError):verify_external(rec,v,[1]*12,g,known,{j})
