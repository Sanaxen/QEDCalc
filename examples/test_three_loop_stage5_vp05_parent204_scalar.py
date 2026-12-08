import unittest
from examples import three_loop_stage5_vp05_parent204_scalar as m
class TestScalar(unittest.TestCase):
    def test_moments(self):
        self.assertEqual(m.moment(0),1)
        self.assertEqual(m.moment(1),2)
        self.assertEqual(m.sp.cancel(m.moment(2)-4-4/m.d),0)
    def test_first(self):
        self.assertEqual(m.coefficients(1)[1],(m.sp.Rational(4,3),m.sp.Rational(4,3)))
    def test_j6(self):
        r=m.coefficients()[6]
        self.assertEqual([m.evaluate(x,(1000003,17,7)) for x in r],[873438,527858])
        self.assertEqual([m.evaluate(x,(1000033,19,11)) for x in r],[335923,523634])
    def test_projection_lookup(self):
        target=(1,2,3)
        row={"integral":[1,2,3],"projected_expansion":[]}
        self.assertIs(m.find_projection([row],target),row)
        with self.assertRaises(ValueError):
            m.find_projection([],target)
        with self.assertRaises(ValueError):
            m.find_projection([row,row],target)
