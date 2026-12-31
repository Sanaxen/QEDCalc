"""Exact simultaneous scalar-product transform checks; no host trace needed."""
import unittest
import sympy as sp
from examples import three_loop_q41_coefficient_prepare as prep

class Q41PrepareTests(unittest.TestCase):
    def witness(self):
        return {"reflection":True,"loop_momentum_transform":{"k":"-r","l":"-l","r":"-k"},
                "external_momentum_transform":{"p":"p+q","q":"-q"},
                "physical_propagator_permutation":list(range(9,0,-1))}

    def test_bilinear_reflection(self):
        a,b,c,d,e=sp.symbols("SP__k__p SP__l__q SP__k__r SP__p__p SP__p__q")
        x,y,u,v,w,t,h=sp.symbols("SP__p__r SP__q__r SP__l__q SP__k__r SP__p__p SP__p__q SP__q__q")
        expr=a+b+2*c+3*d+5*e
        self.assertEqual(prep.transform_scalar_products(expr,self.witness()),
                         -x-y+u+2*v+3*(w+2*t+h)-5*(t+h))

    def test_reject_bad_witness_and_unknown_product(self):
        w=self.witness()
        w["loop_momentum_transform"]["k"]="l"
        with self.assertRaises(ValueError):
            prep.transform_scalar_products(sp.Symbol("SP__k__p"),w)
        with self.assertRaises(ValueError):
            prep.transform_scalar_products(sp.Symbol("SP__k__p'"),self.witness())

if __name__=="__main__":
    unittest.main()
