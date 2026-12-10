import unittest
from examples.three_loop_stage5_vp05_202203_residual_symmetry import expand_rules,sp

class RuleGraphTests(unittest.TestCase):
    def test_protected_identity(self):
        m=(1,);a=(2,)
        rows,cycles=expand_rules({m:{m:1},a:{m:2}},{m})
        self.assertEqual(rows,{a:{m:2}})
        self.assertEqual(cycles,[])
    def test_cycle_preserved(self):
        a,b,c=(1,),(2,),(3,)
        rows,cycles=expand_rules({a:{b:1},b:{a:1},c:{a:2}},set())
        self.assertEqual(cycles,[a,b])
        self.assertEqual(rows,{a:{a:1},b:{b:1},c:{a:2}})
    def test_acyclic_expansion(self):
        a,b,m=(1,),(2,),(3,)
        rows,cycles=expand_rules({a:{b:2},b:{m:3}},{m})
        self.assertEqual(rows[a],{m:6})
        self.assertEqual(cycles,[])
