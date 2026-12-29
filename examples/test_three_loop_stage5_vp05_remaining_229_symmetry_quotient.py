import unittest
from examples.three_loop_stage5_vp05_remaining_229_symmetry_quotient import *

class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual({sector(k) for k in FOCUS},{101,229})
        self.assertTrue(all(eligible(k) for k in FOCUS))
        self.assertFalse(eligible((0,)*12))
    def test_joint_focus(self):
        m=(0,)*12
        e=Focus(POINTS[0],{m},FOCUS)
        self.assertLess(e.order(PARTNER),e.order(RES))
        self.assertLess(e.order(PARTNER),e.order(RES229))
        e.insert({RES:1,PARTNER:1000002},0)
        e.insert({RES229:1,RES:1000002,m:1000001},1)
        e.insert({PARTNER:1,m:1000000},2)
        self.assertEqual(e.form({RES:1})[0],{m:3})
        self.assertEqual(e.form({RES229:1})[0],{m:5})
    def test_scalar_symmetry(self):
        Y=sp.symbols("Y0:12")
        img,row=symmetry_row(RES,[(0,2,1),(2,0,1),(5,5,-1),(6,6,-1)],Y,Y)
        self.assertEqual(img,{PARTNER:F.one})
        self.assertEqual(row,{RES:F.one,PARTNER:-F.one})
