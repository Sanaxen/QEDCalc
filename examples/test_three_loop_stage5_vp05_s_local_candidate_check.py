import json
import unittest
from examples.three_loop_stage5_vp05_s_local_candidate_check import compare,fmt,jobs,GAPS,DEFERRED
class Tests(unittest.TestCase):
    def test_exact_sector_and_lower(self):
        a=(1,1)+(0,)*10;b=(1,)+(0,)*11
        r=compare({"targets":[fmt(a)],"sector":3},[fmt(a),fmt(b)],{a,b})
        self.assertTrue(r["exact_sector_match"])
        self.assertFalse(r["outside_global_candidates"])
    def test_missing_extra(self):
        a=(1,1)+(0,)*10;b=(2,1)+(0,)*10
        r=compare({"targets":[fmt(a)],"sector":3},[fmt(b)],{a})
        self.assertFalse(r["exact_sector_match"])
        self.assertEqual(r["missing"],[fmt(a)])
        self.assertEqual(r["same_sector_extra"],[fmt(b)])
    def test_plan(self):
        def k(s):return tuple(int(bool(s&(1<<i))) for i in range(12))
        masters={k(s) for s in GAPS}
        masters.update(k(s) for s in range(1,4096) if s not in GAPS and len(masters)<63)
        plan=jobs(masters,GAPS)
        self.assertEqual({x["sector"] for x in plan},GAPS-DEFERRED)
        self.assertTrue(all(x["seed"]==[min(8,x["sector"].bit_count()+2),6,2] for x in plan))
        self.assertTrue(all(set(x["targets"])<=set(x["preferred"]) for x in plan))
