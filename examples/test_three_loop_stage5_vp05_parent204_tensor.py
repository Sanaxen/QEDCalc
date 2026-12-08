import unittest
from examples import three_loop_stage5_vp05_parent204_tensor as m

class TestTensor(unittest.TestCase):
    def test_angular(self):
        s=m.sp
        self.assertEqual(m.angular((1,),((s.S.One,),),m.d),0)
        self.assertEqual(s.cancel(m.angular((4,),((s.S.One,),),m.d)-3/(m.d*(m.d+2))),0)
    def test_projection(self):
        s=m.sp
        u2=m.old.dot(1,1)
        up=m.old.dot(1,3)
        self.assertEqual(s.cancel(m.project(up**2)-m.project(u2)/m.d),0)
        uv=m.old.dot(1,2)
        self.assertEqual(s.cancel(m.project(uv)-m.uw*m.vw/m.t),0)
    def test_scalar(self):
        self.assertEqual(m.reduce_projected(m.t**6)[0],m.scalar.coefficients()[6])
        self.assertIsNone(m.reduce_projected(1/m.t)[0])
        self.assertEqual(m.reduce_projected(m.A*m.C/m.t)[0],(0,0))
    def test_pinches(self):
        self.assertEqual(m.bubble_factor(1,0),(0,1))
        self.assertEqual(m.bubble_factor(2,0),(0,m.t))
        self.assertEqual(m.sp.cancel(m.bubble_factor(3,0)[1]-m.t**2-4*m.t/m.d),0)
