import unittest
from examples import three_loop_stage5_vp05_s_euler_audit as m

class EulerTest(unittest.TestCase):
    def test_exact_generic_index(self):
        r=m.exact_euler()
        self.assertEqual([r[k] for k in ("base_euler","branch_v_euler","branch_h_euler","branch_intersection_euler")],[0,1,-1,-3])
        self.assertEqual([x["euler"] for x in r["fixed_loci"]],[-3,1,5,-3])
        self.assertEqual([x["signed_euler"] for x in r["fixed_loci"]],[3,1,5,3])
        self.assertEqual(r["determinant_twisted_signed_euler_index"],3)
        self.assertFalse(r["cohomology_concentration_proven"])
        self.assertFalse(r["concrete_candidate_independence_proven"])

if __name__=="__main__":unittest.main()
