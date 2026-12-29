import unittest
import sympy as sp
from examples import three_loop_stage5_vp05_s_candidate_symbols as m

class SymbolTests(unittest.TestCase):
    def test_geometry(self):
        rows,masses=m.full_geometry()
        self.assertEqual(rows[8:],((1,-1,0,0,0),(0,1,-1,0,0),(0,0,1,1,0),(0,0,1,0,1)))
        self.assertEqual(masses[8:],(False,)*4)
    def test_canonical_signed_geometry(self):
        from three_loop.master_basis_api import PropagatorSpec,_vector_to_kira
        rows,masses=m.full_geometry()
        names=sp.symbols("k l r p q")
        props=[PropagatorSpec(_vector_to_kira(dict(zip(map(str,names),row))),
                  "m2" if massive else "0") for row,massive in zip(rows,masses)]
        self.assertEqual(m.verify_canonical_geometry(props),[1,2,3,4])
        wrong=list(props);wrong[0]=PropagatorSpec("k+p+q","m2")
        with self.assertRaises(RuntimeError):m.verify_canonical_geometry(wrong)
        wrong=list(props);wrong[0]=PropagatorSpec(props[0].momentum,"0")
        with self.assertRaises(RuntimeError):m.verify_canonical_geometry(wrong)
        wrong=list(props);wrong[0],wrong[1]=wrong[1],wrong[0]
        with self.assertRaises(RuntimeError):m.verify_canonical_geometry(wrong)
        wrong=list(props);wrong[0]=PropagatorSpec(props[0].momentum+"+1","m2")
        with self.assertRaises(RuntimeError):m.verify_canonical_geometry(wrong)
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
