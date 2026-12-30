import unittest
import sympy as sp
from examples import three_loop_stage5_vp05_s_symbol_localization as m

class LocalizationTests(unittest.TestCase):
    def test_finite_power(self):
        x=sp.symbols("x")
        B=sp.groebner([x*x*(x-1)],x,domain=sp.QQ)
        # In QQ[x]/(x^2*(x-1)), localization by x kills the nilpotent
        # zero component. The stable image is one-dimensional.
        red=lambda f:B.reduce(sp.expand(f))[1]
        self.assertEqual(red(x**4),x*x)
        columns=[sp.Poly(red(x**4*f),x) for f in (1,x,x*x)]
        self.assertEqual(sp.Matrix([[f.nth(i) for f in columns] for i in range(3)]).rank(),1)
    def test_curve_script(self):
        keys=[(0,1,1,-1,0,1,1,1,0,0,0,0),(0,1,1,0,-1,1,1,1,0,0,0,0),(0,1,1,0,0,1,1,1,0,0,0,0)]
        self.assertIn("VP05_LOC_CURVE_KERNEL_NONZERO",m.build_230(keys))
    def test_finite_script(self):
        keys=[(1,-1,1,1,0,1,1,1,0,0,0,0),(1,0,1,1,-2,1,1,1,0,0,0,0),(1,0,1,1,-1,1,1,1,0,0,0,0),(1,0,1,1,0,1,1,1,-1,0,0,0),(1,0,1,1,0,1,1,1,0,0,0,0)]
        script=m.build_finite(237,keys)
        self.assertNotIn("ideal K=I,b*D-1;",script)
        self.assertIn("poly PB=reduce(PH*PX,B0);",script)
        self.assertIn("VP05_LOC_BOTH_RANK",script)
    def test_prefix(self):
        raw="VP05_SYMBOL_SCHEME_DIM\n0\nVP05_SYMBOL_SCHEME_RANK\n4\nVP05_SYMBOL_REGULAR_START\n"
        self.assertEqual(m.scheme_prefix(raw,4,239),4)
        with self.assertRaises(RuntimeError):m.scheme_prefix(raw,5,239)

if __name__=="__main__":unittest.main()
