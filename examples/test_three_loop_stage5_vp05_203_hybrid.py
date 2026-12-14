import unittest
from examples.three_loop_stage5_vp05_203_hybrid import verify_update
from examples.three_loop_stage5_vp05_203_fermat_row_benchmark import F,parse
class HybridTests(unittest.TestCase):
    def test_cross_product(self):
        d,z=F.gens
        x=(d+1)/(z-2);c=(d-z)/(d+2);y=(z+1)/(d-1)
        q=x-c*y
        self.assertTrue(verify_update(q,x,c,y))
        self.assertFalse(verify_update(q+1,x,c,y))
    def test_zero_and_text(self):
        d,z=F.gens
        v=(d+z)/(d-z)
        self.assertTrue(verify_update(F.zero,v,F.one,v))
        self.assertEqual(parse(str(v)),v)
if __name__=="__main__":unittest.main()
