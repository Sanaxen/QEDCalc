import unittest
from examples.three_loop_stage5_vp05_205_integrated_review import *

class Tests(unittest.TestCase):
    def test_inverse(self):
        a=((1,2,3),(0,1,4),(5,6,0))
        d=inverse3(a)
        self.assertEqual(tuple(tuple(sum(a[i][k]*d[k][j] for k in range(3)) for j in range(3)) for i in range(3)),((1,0,0),(0,1,0),(0,0,1)))
    def test_full_symmetry(self):
        v=[(1,0,0,0,0),(0,1,0,0,0),(0,0,1,0,0),(1,0,0,1,0),(0,1,0,1,0)]
        maps=permutations(v,["m"]*5)
        self.assertIn((1,0,2,4,3),[m["permutation"] for m in maps])
        self.assertTrue(all(abs(Fraction(m["determinant"]))==1 for m in maps))
        self.assertEqual(image((2,-3,1,0,0),(1,0,2,4,3)),(-3,2,1,0,0))
    def test_cone_transfer(self):
        masters={(1,0,0),(0,1,0)}
        h=[dict(sector=2,historical_classification="LOCAL")]
        self.assertEqual(len(transfer(1,h,masters,[dict(permutation=(1,0,2))])),1)
        self.assertEqual(transfer(1,h,masters,[dict(permutation=(0,1,2))]),[])
