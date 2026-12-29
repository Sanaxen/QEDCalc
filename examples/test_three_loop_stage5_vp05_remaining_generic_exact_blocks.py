import unittest
from fractions import Fraction
from examples import three_loop_stage5_vp05_remaining_exact_blocks as b
from examples import three_loop_stage5_vp05_remaining_generic_exact_blocks as m

class Arithmetic:
    one=Fraction(1)
    def multiply(self,x,y):return x[0]*y[0],x[1]*y[1]
    def add(self,x,y):return x[0]*y[1]+y[0]*x[1],x[1]*y[1]

def pair(x):return Fraction(x),Fraction(1)
def value(x):return x[0]/x[1]

class BlockTests(unittest.TestCase):
    def test_matching_augment_and_dependency(self):
        e=[{0:1,1:1},{0:1},{1:1,2:1}]
        ma=b.matching(e)
        self.assertEqual(set(ma.values()),{0,1,2})
        self.assertEqual(b.blocks(e,ma),[[0],[1],[2]])
    def test_scc(self):
        e=[{0:1,1:1},{0:1,1:1},{1:1,2:1}]
        self.assertEqual(b.blocks(e,b.matching(e)),[[0,1],[2]])
    def test_exact_block_solve(self):
        e=[{0:pair(2),1:pair(3)},{0:pair(1),1:pair(-1)}]
        r=b.solve_block(Arithmetic(),e,[pair(7),pair(1)])
        self.assertEqual({k:value(v) for k,v in r.items()},{0:2,1:1})
    def test_singular(self):
        with self.assertRaises(RuntimeError):b.solve_block(Arithmetic(),[{0:pair(1)},{0:pair(1)}],[pair(1),pair(2)])
    def test_missing_matching(self):
        with self.assertRaises(RuntimeError):b.matching([{0:1},{0:1}])
    def test_shared_gate_negative(self):
        with self.assertRaises(RuntimeError):m.validate_shared(dict(status="bad"))
    def test_symbolic_exact_block(self):
        from examples.three_loop_stage5_vp05_203_independent_audit import F,parse
        class Symbolic:
            one=F.one
            def multiply(self,x,y):return (x[0]*y[0],x[1]*y[1])
            def add(self,x,y):return (x[0]*y[1]+y[0]*x[1],x[1]*y[1])
        d,z=parse("d"),parse("z")
        r=b.solve_block(Symbolic(),[{0:(d,F.one),1:(F.one,F.one)},{0:(F.one,F.one),1:(z,F.one)}],[(F.one,F.one),(F.zero,F.one)])
        self.assertEqual(r[0][0]/r[0][1],z/(d*z-1))
        self.assertEqual(r[1][0]/r[1][1],-F.one/(d*z-1))

if __name__=="__main__":unittest.main()
