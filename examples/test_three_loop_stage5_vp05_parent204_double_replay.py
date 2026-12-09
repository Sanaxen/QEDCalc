import unittest
from examples import three_loop_stage5_vp05_parent204_double_replay as m

class ReplayTest(unittest.TestCase):
    def test_radial_laurent_retained(self):
        k=list(m.BASE);k[2]=k[6]=2;k[9]=-1
        e=list(k);e[9]=0;e[4]=1
        self.assertEqual(m.terms(1/m.t,k),{tuple(e):1})
    def test_radial_factor_cancels(self):
        k=list(m.BASE);k[2]=k[6]=2;k[4]=-1;k[9]=-1
        poly=m.project_linear(m.old.dot(1,2),tuple(k))
        self.assertEqual(m.sp.cancel(poly-m.r.m.uw*m.r.m.vw),0)
        self.assertTrue(all(x[4]<=0 for x in m.terms(poly,k)))
    def test_reflection(self):
        k=list(m.BASE);k[2]=3;k[9]=-1
        poly=m.project_linear(m.old.dot(1,2),tuple(k))
        self.assertEqual(m.sp.cancel(poly+m.r.m.uw/2),0)
    def test_pinched_line(self):
        k=list(m.BASE);k[2]=k[6]=2;k[9]=-1
        e=list(k);e[9]=0;e[2]-=1
        self.assertEqual(m.terms(m.A,k),{tuple(e):1})
    def test_non_laurent_rejected(self):
        with self.assertRaises(ValueError):
            m.terms(1/(m.t+1),m.BASE)

if __name__=="__main__":unittest.main()
