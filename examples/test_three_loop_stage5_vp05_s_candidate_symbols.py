import unittest
import sympy as sp
from examples import three_loop_stage5_vp05_s_candidate_symbols as m

class SymbolTests(unittest.TestCase):
    def test_geometry(self):
        rows,masses=m.full_geometry()
        self.assertEqual(rows[8:],((1,-1,0,0,0),(0,1,-1,0,0),(0,0,1,1,0),(0,0,1,0,1)))
        self.assertEqual(masses[8:],(False,)*4)
    def test_230(self):
        keys=[(0,1,1,-1,0,1,1,1,0,0,0,0),(0,1,1,0,-1,1,1,1,0,0,0,0),(0,1,1,0,0,1,1,1,0,0,0,0)]
        x,z,G,v=m.symbols(230,keys)
        self.assertEqual(v[-1],1)
        self.assertNotEqual(v[0],v[1])
        self.assertEqual(m.curve_symbol_rank(keys)["rank"],2)
        self.assertEqual(sp.Poly(G,*x,z).domain,sp.ZZ)
        code=m.build(230,keys)
        self.assertIn("ideal K=I,b*D-1;",code)
        self.assertIn("ideal J=I,b;",code)
    def test_parse(self):
        s="VP05_SYMBOL_SCHEME_DIM\n1\nVP05_SYMBOL_SCHEME_RANK\n3\nVP05_SYMBOL_REGULAR_DIM\n0\nVP05_SYMBOL_REGULAR_RANK\n2\nVP05_LP_COMPLETE\n"
        r=m.parse(s,3);self.assertTrue(r["full_scheme_rank"]);self.assertFalse(r["full_regular_rank"])
        with self.assertRaises(RuntimeError):m.parse(s.replace("REGULAR_RANK\n2","REGULAR_RANK\n4"),3)
        with self.assertRaises(RuntimeError):m.parse(s.replace("VP05_LP_COMPLETE","? error"),3)

if __name__=="__main__":unittest.main()
