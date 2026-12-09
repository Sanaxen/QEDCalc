import unittest
from examples import three_loop_stage5_vp05_parent204_single_vector as m
class TestSingleVector(unittest.TestCase):
    def test_geometry(self):
        m.verify_geometry(m.old.build_family_spec("VP05_full").propagators)
    def test_moment(self):
        self.assertEqual(m.sp.cancel(m.average(m.t,1,0,2)-(m.t+1)**2-4*m.t/m.d),0)
    def test_known(self):
        for i,expected in [(0,[(475846,320884),(116395,300500)]),(2,[(873438,527858),(335923,523634)]),(4,[(145479,26172),(730849,123122)]),(6,[(939645,447714),(63111,897359)])]:
            rr,_,neg=m.m.reduce_projected(m.average(*m.specifications()[i]))
            self.assertFalse(any(neg))
            self.assertEqual([tuple(m.m.evaluate(c,pt) for c in rr) for pt in m.old.POINTS],expected)
    def test_swap(self):
        a=m.m.reduce_projected(m.average(*m.specifications()[3]))[0]
        b=m.m.reduce_projected(m.average(*m.specifications()[6]))[0]
        self.assertEqual(a,b)
