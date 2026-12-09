import unittest
from examples import three_loop_stage5_vp05_parent204_residual_replay as r

class TestResidualReplay(unittest.TestCase):
    def test_external_second_moments(self):
        o=r.old
        for i in range(3):
            for j in range(3):
                gij=o.dot(min(i,j),max(i,j))
                for a,b,factor in [(3,3,1),(4,4,r.z),(3,4,-r.z/2)]:
                    got=r.global_average(o.dot(i,a)*o.dot(j,b))
                    self.assertEqual(r.sp.cancel(got-factor*gij/r.d),0)
    def test_internal_second_moment(self):
        expected=(r.m.uw*r.m.vw/r.t)**2+r.m.ur*r.m.vr/(r.d-1)
        self.assertEqual(r.sp.cancel(r.internal_average(r.old.dot(1,2)**2)-expected),0)
    def test_pure_reference(self):
        props=r.old.build_family_spec("VP05_full").propagators
        _,moms=r.m.cov.centered(props)
        poly=r.m.cov.structure.r.polynomial(moms[1],props[1].mass)
        got=r.internal_average(r.global_average(r.sp.expand(poly**5)))
        expected=r.s.average(*r.s.specifications()[1],n=5)
        self.assertEqual(r.sp.cancel(got-expected),0)
