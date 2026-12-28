import unittest
from examples.three_loop_stage5_vp05_remaining_230_symmetry_quotient import *

class Tests(unittest.TestCase):
    def test_focus(self):
        m=(0,)*12;p=(1,)*12
        e=Focus(POINTS[0],{m},{RES})
        self.assertLess(e.order(p),e.order(RES))
        self.assertLess(e.order(PARTNER),e.order(RES))
        self.assertLess(e.order(RES),e.order(m))
        e.insert({RES:1,PARTNER:1000002},0)
        e.insert({PARTNER:1,m:1000001},1)
        self.assertEqual(e.form({RES:1},True)[0],{m:2})
    def test_symmetry_row(self):
        Y=sp.symbols("Y0:12")
        matched=[(1,2,1),(2,1,1),(5,5,1),(6,7,-1),(7,6,-1)]
        img,row=symmetry_row(RES,matched,Y,Y)
        self.assertEqual(img,{PARTNER:F.one})
        self.assertEqual(row,{RES:F.one,PARTNER:-F.one})
    def test_eligible(self):
        self.assertTrue(eligible(RES))
        self.assertFalse(eligible((0,)*12))
