import unittest
from examples.three_loop_stage5_vp05_202203_basis_inventory import shape
class BasisInventoryTests(unittest.TestCase):
    def test_sector202(self):
        k=(0,1,0,1,-2,0,1,2,0,0,0,0)
        self.assertEqual(shape(k),{"sector":202,"positive_lines":[2,4,7,8],"r":5,"s":2,"dots":1})
    def test_sector203(self):
        k=(1,1,-1,1,0,0,1,1,0,0,0,0)
        self.assertEqual(shape(k),{"sector":203,"positive_lines":[1,2,4,7,8],"r":5,"s":1,"dots":0})
