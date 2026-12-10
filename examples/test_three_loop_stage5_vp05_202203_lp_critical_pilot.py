import unittest
import sympy as s
from examples.three_loop_stage5_vp05_202203_lp_critical_pilot import polynomials,compute
class CriticalTests(unittest.TestCase):
    def test_banana_polynomials(self):
        x,z,U,F=polynomials(202)
        import itertools
        u=sum(s.prod(c) for c in itertools.combinations(x,3))
        self.assertEqual(s.expand(U-u),0)
        self.assertEqual(s.expand(F-u*sum(x)+z*s.prod(x)),0)
    def test_specialization(self):
        for sec in (202,203):
            r=compute(sec,s.S.Zero)
            self.assertEqual(r["quotient_dimension"],1)
            self.assertEqual(r["invariant_dimension"],1)
    def test_generic_symmetry(self):
        x,z,U,F=polynomials(203)
        self.assertEqual(s.expand((U+F).xreplace({x[3]:x[4],x[4]:x[3]})-U-F),0)
