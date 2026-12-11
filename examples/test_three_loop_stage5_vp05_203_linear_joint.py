import unittest
from examples.three_loop_stage5_vp05_203_linear_joint import solve
class JointTests(unittest.TestCase):
    def test_coupled(self):
        a,b,m=(1,),(2,),(3,)
        rules,_,_,rank,nrank=solve([{a:1,b:1,m:-3},{a:1,b:-1,m:-1}],{m})
        self.assertEqual((rank,nrank),(2,2))
        self.assertEqual(rules,{a:{m:2},b:{m:1}})
    def test_free(self):
        a,b,m=(1,),(2,),(3,)
        self.assertEqual(solve([{a:1,b:1,m:-3}],{m})[0],{})
