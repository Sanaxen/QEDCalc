import unittest
from examples.three_loop_stage5_vp05_remaining_external_symmetry import *

class Tests(unittest.TestCase):
    def test_gram(self):
        z=sp.Symbol("z");g=sp.Matrix([[1,-z/2],[-z/2,z]])
        es=gram_maps(g);self.assertEqual(len(es),4)
        self.assertIn(((1,1),(0,-1)),es)
        self.assertNotIn(((1,1),(0,1)),es)
    def test_external_vector(self):
        self.assertEqual(external_vector((1,0,0,1,2),((1,1),(0,-1))),(1,0,0,1,-1))
    def test_map_and_independent_check(self):
        z=sp.Symbol("z");g=sp.Matrix([[1,-z/2],[-z/2,z]])
        # The fourth line k1+p maps to k1+p+q while the 3 loop lines stay.
        v=[(1,0,0,0,0),(0,1,0,0,0),(0,0,1,0,0),(1,0,0,1,0),(1,0,0,1,1)]
        m=[1]*5;src=(1,1,1,1,0);dst=(1,1,1,0,1);E=((1,1),(0,-1))
        found=list(maps(src,dst,v,m,E));self.assertTrue(found)
        for mapping,matched in found:check_map(src,dst,v,m,g,E,mapping,matched)
        mapping,matched=found[0]
        with self.assertRaises(RuntimeError):check_map(src,dst,v,m,g,((1,1),(0,1)),mapping,matched)
