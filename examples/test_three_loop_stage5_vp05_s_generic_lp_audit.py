import unittest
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
    def test_parser(self):
        s="VP05_LP_DIM\n0\nVP05_LP_QUOTIENT_DIM\n3\nVP05_LP_TRACE\n3\nVP05_LP_TRACE\n1\nVP05_LP_INVARIANT_DIM\n2\nVP05_LP_PROJECTOR_NONZERO\n0\nVP05_LP_COMPLETE\n"
        self.assertEqual(m.parse_log(s,"reynolds_projector",2)["invariant_dimension"],2)
        with self.assertRaises(RuntimeError):m.parse_log(s.replace("TRACE\n1","TRACE\n0"),"reynolds_projector",2)
        with self.assertRaises(RuntimeError):m.parse_log(s.replace("COMPLETE","INVALID"),"reynolds_projector",2)
        s="VP05_LP_DIM\n0\nVP05_LP_INVARIANT_DIM\n6\nVP05_LP_EVEN_CONTRACTION\n1\nVP05_LP_COMPLETE\n"
        self.assertEqual(m.parse_log(s,"even_gradient_contraction",2)["invariant_dimension"],6)

if __name__=="__main__":unittest.main()
