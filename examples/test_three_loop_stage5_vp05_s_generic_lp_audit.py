import unittest
import sympy as sp
from examples import three_loop_stage5_vp05_s_generic_lp_audit as m
from examples import three_loop_stage5_vp05_remaining_lp_invariant_audit as old

class LPTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(m.EXPECTED),14)
        self.assertEqual(sum(m.EXPECTED.values()),46)
    def test_prior_polynomials(self):
        for sec in (229,238):
            self.assertEqual(m.polynomials(sec),old.polynomials(sec))
    def test_methods(self):
        _,g,method=m.build_script(202)
        self.assertEqual((g,method),(24,"reynolds_projector"))
        _,g,method=m.build_script(203)
        self.assertEqual((g,method),(8,"reynolds_projector"))
        _,g,method=m.build_script(229)
        self.assertEqual((g,method),(2,"even_gradient_contraction"))
    def test_integer_serialization(self):
        x,z=sp.symbols("x z")
        e=x**2/4+z*x/3-sp.Rational(5,7)
        out=m.singular_integer_polynomial(e,(x,),z)
        self.assertNotIn("/",out)
        self.assertEqual(sp.expand(sp.sympify(out.replace("^","**"))-84*e),0)
        for sec in (207,229,231,237,238,239):
            script,_,method=m.build_script(sec)
            self.assertEqual(method,"even_gradient_contraction")
            ideal=next(line for line in script.splitlines() if line.startswith("ideal I="))
            self.assertNotIn("/",ideal)
            for e in ideal[len("ideal I="):-1].split(","):
                self.assertEqual(sp.Poly(sp.sympify(e.replace("^","**"))).domain,sp.ZZ)
    def test_230_curve(self):
        data=m.sector230_critical_curve()
        self.assertTrue(data["positive_dimensional"])
        self.assertFalse(data["isolated_quotient_count_applicable"])
        self.assertEqual(data["critical_value"],"27/4096")
        self.assertEqual(data["exact_zero_remainders"],6)
    def test_parser(self):
        s="VP05_LP_DIM\n0\nVP05_LP_QUOTIENT_DIM\n3\nVP05_LP_TRACE\n3\nVP05_LP_TRACE\n1\nVP05_LP_INVARIANT_DIM\n2\nVP05_LP_PROJECTOR_NONZERO\n0\nVP05_LP_COMPLETE\n"
        self.assertEqual(m.parse_log(s,"reynolds_projector",2)["invariant_dimension"],2)
        with self.assertRaises(RuntimeError):m.parse_log(s.replace("TRACE\n1","TRACE\n0"),"reynolds_projector",2)
        with self.assertRaises(RuntimeError):m.parse_log(s.replace("COMPLETE","INVALID"),"reynolds_projector",2)
        s="VP05_LP_DIM\n0\nVP05_LP_INVARIANT_DIM\n6\nVP05_LP_EVEN_CONTRACTION\n1\nVP05_LP_COMPLETE\n"
        self.assertEqual(m.parse_log(s,"even_gradient_contraction",2)["invariant_dimension"],6)

if __name__=="__main__":unittest.main()
