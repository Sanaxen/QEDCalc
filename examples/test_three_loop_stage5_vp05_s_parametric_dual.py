import unittest
from examples import three_loop_stage5_vp05_s_parametric_dual as m

class DualTest(unittest.TestCase):
    def test_all_ibp_directions(self):
        r=m.ibp_geometry()
        self.assertEqual(r["exact_directions"],15)
        self.assertTrue(r["matrix_variation_verified"])
    def test_230_period(self):
        keys=[(0,1,1,-1,0,1,1,1,0,0,0,0),(0,1,1,0,-1,1,1,1,0,0,0,0),(0,1,1,0,0,1,1,1,0,0,0,0)]
        r=m.sector230_period(keys)
        self.assertEqual(r["formal_dual_rank"],3)
        self.assertEqual(r["normal_hessian_determinant"],"-243/65536")
        self.assertEqual(r["residue_row"],["-16/3","-32/3","1"])

if __name__=="__main__":unittest.main()
