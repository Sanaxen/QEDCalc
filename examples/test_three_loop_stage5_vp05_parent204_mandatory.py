import unittest
from examples import three_loop_stage5_vp05_parent204_mandatory as m

class MandatoryTest(unittest.TestCase):
    def test_projection(self):
        key=list(m.BASE);key[2]=2;key[5]=-1
        k=list(m.BASE);k[2]=2;k[4]=-1
        self.assertEqual(m.projected_terms(m.t+m.A,key),{tuple(k):1,m.BASE:1})
    def test_pinch(self):
        key=list(m.BASE);key[2]=2;key[5]=-1
        k=list(m.BASE);k[2]=2;k[3]=0
        self.assertEqual(m.projected_terms(m.B,key),{tuple(k):1})
    def test_unsupported(self):
        with self.assertRaises((ValueError,m.sp.PolynomialError)):
            m.projected_terms(1/m.t,m.BASE)
        with self.assertRaises(ValueError):
            m.projected_terms(m.t*m.A,m.BASE)

if __name__=="__main__":unittest.main()
