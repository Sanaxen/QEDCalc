import unittest
from examples.three_loop_stage5_vp05_203_ten_audited_integration import compose, field, read_rules
from examples.three_loop_stage5_vp05_203_independent_audit import F, parse

class TestTenRuleIntegration(unittest.TestCase):
    def test_compose_exact_cancellation(self):
        m,n,u,v,t=(1,),(2,),(3,),(4,),(5,)
        old={t:{u:parse("d/z"),v:F.one,m:parse("-d")}}
        uv={u:{m:parse("z"),n:parse("1/d")},v:{n:parse("-1/z")}}
        self.assertEqual(compose(old,uv,{m,n},{u,v,t})[t],{})
    def test_compose_nontrivial(self):
        m,u,t=(1,),(2,),(3,)
        self.assertEqual(compose({t:{u:parse("d+z")}}, {u:{m:parse("1/d")}}, {m},{u,t})[t],
                         {m:parse("(d+z)/d")})
    def test_reject_scope(self):
        m,u,t=(1,),(2,),(3,)
        for old,uv in (({t:{t:F.one}},{u:{m:F.one}}),({t:{u:F.one}},{u:{t:F.one}})):
            with self.assertRaises(RuntimeError):
                compose(old,uv,{m},{u,t})
    def test_field_order(self):
        self.assertEqual(field({(1,):parse("d+2*z")},(101,7,17)),{(1,):31})
    def test_duplicate_rules(self):
        x={"target":[1],"row":[[[2],"1"]]}
        with self.assertRaises(RuntimeError):read_rules([x,x])
