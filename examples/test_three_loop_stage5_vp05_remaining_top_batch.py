import unittest
from examples.three_loop_stage5_vp05_remaining_top_batch import *

class Tests(unittest.TestCase):
    def test_scope_206(self):
        k=(0,1,2,1,0,0,1,1,0,0,0,0)
        self.assertEqual(sector(k),206)
        self.assertEqual(bounds([k],206),[(6,0),(7,0),(7,1)])
    def test_scope_237(self):
        k=(1,0,2,1,0,1,1,1,0,-4,0,0)
        self.assertEqual(sector(k),237)
        plan=bounds([k],237)
        self.assertIn((7,4),plan);self.assertIn((8,5),plan)
    def test_weighted_witness(self):
        m=(0,1,1,1,0,0,1,1,0,0,0,0)
        t=(0,1,2,1,0,0,1,1,0,0,0,0)
        e=Block(POINTS[0],206,{t},{m})
        e.insert({t:F.one,m:-F.one},0)
        self.assertEqual(e.form({t:1},True),({m:1},{0:1}))
