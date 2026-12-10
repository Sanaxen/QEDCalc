import unittest
from examples.three_loop_stage5_vp05_202203_three_line_retry import mass_match
class MassTests(unittest.TestCase):
    def test_m2(self):
        self.assertTrue(mass_match(["m2","m2","m2","m2"],[0,1,2],(0,1,1,1)))
    def test_reject(self):
        self.assertFalse(mass_match(["1","1","1"],[0,1,2],(1,1,1)))
        self.assertFalse(mass_match(["m2","m2","m2","0"],[0,1,2],(0,1,1,1)))
        self.assertFalse(mass_match(["m2","m2","m2"],[0,1,2],(2,1,1)))
