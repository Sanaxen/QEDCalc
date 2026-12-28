import unittest
import sympy as sp
from examples.three_loop_stage5_vp05_local_affine_target_review import *

class Tests(unittest.TestCase):
    def test_local_map(self):
        v=[(1,0,0,0,0),(0,1,0,0,0),(0,0,1,0,0),(1,0,0,1,0),(0,1,0,0,1)]
        src=(1,1,1,0,0);dst=(1,0,1,0,1)
        found=list(local_maps(src,dst,v,["m"]*5))
        self.assertTrue(found)
        for mapping,changed,matched in found:
            self.assertEqual(abs(det3([r[:3] for r in mapping])),1)
            for i,j,s in matched:self.assertEqual(changed[i],tuple(s*x for x in v[j]))
    def test_poly_expansion(self):
        Y=sp.symbols("Y0:3")
        row=numerator_image((1,-2,0),(1,0,0),(Y[0],Y[1]+Y[2],Y[2]),Y,sp)
        self.assertEqual(row,{(1,-2,0):F.one,(1,-1,-1):2*F.one,(1,0,-2):F.one})
    def test_denominator_cancellation(self):
        Y=sp.symbols("Y0:3")
        row=numerator_image((1,-1,0),(1,0,0),(Y[0],Y[0]+1,Y[2]),Y,sp)
        self.assertEqual(row,{(0,0,0):F.one,(1,0,0):F.one})

    def test_inverse_shift(self):
        a=((1,0,0,1,2),(1,1,0,0,1),(0,0,-1,1,0))
        b=inverse_mapping(a)
        for i in range(3):
            for c in range(5):
                self.assertEqual(sum(a[i][j]*b[j][c] for j in range(3))+(a[i][c] if c>=3 else 0),int(i==c))
