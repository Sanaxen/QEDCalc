import unittest
from examples import three_loop_stage5_vp05_remaining_final_upper_exact as m

class UpperCompositionTests(unittest.TestCase):
    def setUp(self):
        self.a,self.b=m.RESIDUALS[237]
        self.k=(1,0,0,0,0,0,0,0,0,0,0,0)
        self.j=(0,1,0,0,0,0,0,0,0,0,0,0)
        self.masters={self.k,self.j}
    def test_generic_composition(self):
        c=m.parse("d/(z+1)")
        r,scale=m.compose_upper({self.a:c,self.b:-c,self.k:m.F.one},
            {self.k:m.parse("z"),self.j:m.F(2)},self.masters)
        self.assertEqual(scale,c)
        self.assertEqual(r,{self.k:m.F.one+c*m.parse("z"),self.j:2*c})
    def test_finite_field_agreement_insufficient(self):
        # polynomial vanishes at both sample d values but is not identically zero
        c=m.parse("(d-13)*(d-17)")
        with self.assertRaises(RuntimeError):m.compose_upper({self.a:m.F.one,self.b:-m.F.one+c},{self.k:m.F.one},self.masters)
    def test_nonmaster_difference_rejected(self):
        with self.assertRaises(RuntimeError):m.compose_upper({self.a:m.F.one,self.b:-m.F.one},{self.a:m.F.one},self.masters)
    def test_unexpected_upper_column_rejected(self):
        with self.assertRaises(RuntimeError):m.compose_upper({m.TARGETS[237][0]:m.F.one},{self.k:m.F.one},self.masters)
    def test_exact_zero_cancellation(self):
        r,c=m.compose_upper({self.a:m.F(2),self.b:m.F(-2),self.k:m.F(-2)},{self.k:m.F.one},self.masters)
        self.assertEqual(r,{})
        self.assertEqual(c,m.F(2))
    def test_bad_receipt_rejected(self):
        with self.assertRaises(RuntimeError):m.validate_exact(dict(status="bad"),237)

if __name__=="__main__":unittest.main()
