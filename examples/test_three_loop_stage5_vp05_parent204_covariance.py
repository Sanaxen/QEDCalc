import unittest
from examples import three_loop_stage5_vp05_parent204_covariance as m

class TestCovariance(unittest.TestCase):
    def test_moments(self):
        s=m.sp;d=m.old.D;z=m.old.Z;t=s.Symbol("t")
        self.assertEqual(m.isotropic_moment(1,0,t,1,-z/2,z,d),0)
        self.assertEqual(s.cancel(m.isotropic_moment(2,0,t,1,-z/2,z,d)-t/d),0)
        self.assertEqual(s.cancel(m.isotropic_moment(1,1,t,1,-z/2,z,d)+t*z/(2*d)),0)
        self.assertEqual(s.cancel(m.isotropic_moment(4,0,t,1,-z/2,z,d)-3*t**2/(d*(d+2))),0)
    def test_projection_scope(self):
        x=m.old.dot(0,3);y=m.old.dot(1,3);t=m.old.dot(0,0)
        self.assertEqual(m.sp.cancel(m.average_external(x*x,m.old.D)-t/m.old.D),0)
        self.assertIsNone(m.average_external(x*y,m.old.D))
    def test_center(self):
        from types import SimpleNamespace
        props=[SimpleNamespace(momentum=x,mass="m2") for x in ("k-p-q","k+l-p-q","k+l-p","l-p","k","l","r","r+k","k-l","k-r","l-r","k+q")]
        mapping,moms=m.centered(props)
        self.assertEqual(mapping.jacobian(m.old.MOM[:3]).det(),1)
        props[2].mass="0"
        with self.assertRaisesRegex(ValueError,"Centered"):
            m.centered(props)
