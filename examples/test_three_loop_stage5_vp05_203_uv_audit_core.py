import unittest
from fractions import Fraction
from examples import three_loop_stage5_vp05_203_uv_audit_core as c

class Rational:
    one=Fraction(1)
    def reduce(self,n,d):return (n/d,Fraction(1))
    def multiply(self,a,b):return (a[0]*b[0],a[1]*b[1])
    def add(self,a,b):return (a[0]*b[1]+b[0]*a[1],a[1]*b[1])

A=Rational()
def rat(n,d=1):return Fraction(n),Fraction(d)
def canon(a,v):return a.reduce(*v)
def order(k):return k

class CoreTests(unittest.TestCase):
    def test_chronological_certificate(self):
        p={3:rat(1),2:rat(-2,3),1:rat(5,7)}
        row={3:rat(6),2:rat(-1),1:rat(31,7)}
        c.subtract_pivot(A,row,3,p,order,canon)
        c.verify_relation(row,{2:rat(1),1:rat(1,21)},2,order)
    def test_cross_products_and_wrong_rows(self):
        c.verify_relation({4:rat(3,2),2:rat(9,8)},{4:rat(1),2:rat(3,4)},4,order)
        for row in ({4:rat(3,2),2:rat(1)}, {4:rat(1)}, {5:rat(1),4:rat(1),2:rat(1)}):
            with self.assertRaises(RuntimeError):c.verify_relation(row,{4:rat(1),2:rat(3,4)},4,order)
    def test_triangular_rejection(self):
        with self.assertRaises(RuntimeError):c.subtract_pivot(A,{3:rat(1)},3,{3:rat(1),4:rat(2)},order,canon)
    def test_rule(self):
        piv={4:{4:rat(1),3:rat(-2)},3:{3:rat(1),1:rat(-3)}}
        c.reduce_rule(A,4,{1:rat(6)},piv.get,{1},order,canon)
        with self.assertRaises(RuntimeError):c.reduce_rule(A,4,{1:rat(7)},piv.get,{1},order,canon)
    def test_prefix_corruption(self):
        a=c.chain("initial",0,"k","s");b=c.chain(a,1,"q","t")
        rec=[(0,"k","s",a),(1,"q","t",b)]
        self.assertEqual(c.verify_prefix(rec,["k","q"],["s","t"],"initial"),(2,b))
        for invalid in ([rec[1]], [rec[0],(1,"q","t","bad")],[(0,"x","s",a)]):
            with self.assertRaises(RuntimeError):c.verify_prefix(invalid,["k","q"],["s","t"],"initial")
    def test_native_polynomial_certificate(self):
        try:import flint
        except ImportError:self.skipTest("Native FLINT unavailable here")
        from examples.three_loop_stage5_vp05_203_independent_audit_flint import native_preflight
        from examples.three_loop_stage5_vp05_203_independent_audit import parse
        from examples.three_loop_stage5_vp05_203_uv_unit_arithmetic import canonical
        a=native_preflight()
        def q(s):return canonical(a,a.native(parse(s)))
        row={3:q("d+z"),2:q("1"),1:q("z")}
        p={3:q("1"),2:q("1/(d+z)"),1:q("-d/(d+z)")}
        c.subtract_pivot(a,row,3,p,order,canonical)
        self.assertEqual(set(row),{1})
        self.assertTrue(c.equal_pair(row[1],q("d+z")))
        c.verify_relation(row,{1:q("1")},1,order)
if __name__=="__main__":unittest.main()
