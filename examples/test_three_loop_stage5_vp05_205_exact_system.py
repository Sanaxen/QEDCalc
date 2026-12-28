import unittest
from examples.three_loop_stage5_vp05_205_exact_system import *
M=CANDIDATE
T=(2,)+M[1:]
L=(1,0,1,1,0,0,1,0,0,0,0,0)

class Tests(unittest.TestCase):
    def test_scalar_substitution(self):
        self.assertEqual(substitute_mod({L:3,M:4},{L:{M:F.one}},POINTS[0]),{M:7})
    def test_witness_assembly(self):
        refs=[(T,(0,0))]
        forms=[(n,t,dict(weights=[[0,1]],remainder=[[L,2]])) for n in range(2) for t in range(8)]
        starts=[[{T:1} for _ in range(8)] for n in range(2)]
        ends,records=assemble(refs,forms,starts,lambda k,ij:{T:F.one,L:-2*F.one},
            lambda k:{k:F.one},{L:{M:F.one}},205)
        self.assertEqual(ends,[[{L:2} for _ in range(8)] for n in range(2)])
        self.assertEqual(decode(records[0]["row"]),{T:F.one,M:-2*F.one})
        self.assertEqual(len(records),1)
        forms[0][2]["remainder"]=[[L,3]]
        with self.assertRaises(RuntimeError):
            assemble(refs,forms,starts,lambda k,ij:{T:F.one,L:-2*F.one},lambda k:{k:F.one},{},205)
