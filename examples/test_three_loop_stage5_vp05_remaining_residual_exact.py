import unittest
from examples.three_loop_stage5_vp05_remaining_residual_exact import *

class Tests(unittest.TestCase):
    def test_joint_relation(self):
        a,b,m=((i,)+(0,)*11 for i in (1,2,3))
        rules,rel,piv=exact_relations([{a:F.one,b:-F.one},{a:F.one,b:F.one,m:-F.one}],{m},{a,b})
        self.assertEqual(rules,{a:{m:F.one/2},b:{m:F.one/2}})
        self.assertFalse(rel)
    def test_protect_master(self):
        a,b,m=((i,)+(0,)*11 for i in (1,2,3))
        rules,rel,piv=exact_relations([{a:F.one,b:-F.one},{m:F.one}],{m},{a,b})
        self.assertFalse(rules);self.assertFalse(m in piv);self.assertEqual(rel,[{m:F.one}])
    def test_mod_rules(self):
        a,m=((i,)+(0,)*11 for i in (1,2))
        out,singular=apply_rules([[{a:2}],[{a:3}]], [a],{m},{a:{m:F.one/2}})
        self.assertEqual(out[0],[{m:1}]);self.assertEqual(out[1],[{m:3*pow(2,-1,POINTS[1][0])%POINTS[1][0]}]);self.assertFalse(singular)
    def test_scalar_shape(self):
        self.assertEqual(scalar((2,-3,0,1)),(1,0,0,1))
    def test_singular_point_preserves_unknown(self):
        a,m=((i,)+(0,)*11 for i in (1,2))
        out,singular=apply_rules([[{a:1}],[{a:1}]], [a],{m},{a:{m:F.one/(F.gens[0]-7)}})
        self.assertEqual(out[0],[{a:1}]);self.assertEqual(out[1],[{m:pow(4,-1,POINTS[1][0])}])
        self.assertEqual(len(singular),1)
