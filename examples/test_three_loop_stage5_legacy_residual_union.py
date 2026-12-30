import unittest
from examples.three_loop_stage5_legacy_evidence_review import completed_log, reported_masters
from examples.three_loop_stage5_legacy_residual_union import SETTINGS, plan, full_context_plan

class ResidualTests(unittest.TestCase):
    def test_log(self):
        self.assertTrue(completed_log("Total time: 1"))
        self.assertFalse(completed_log("Total time: 1\nValidation failed: x"))
        self.assertFalse(completed_log("Started"))
    def test_master_log(self):
        k="Q02_full[1,0,0,0,0,0,0,0,0,0,0,0]"
        self.assertEqual(reported_masters("This requested integral is a master integral: "+k,"Q02_full"),{k})
    def test_full_context_keeps_targets(self):
        p={"family":"Q02_full","residual":[str(i) for i in range(14)],
           "preferred":[str(i) for i in range(14,31)],"mandatory":[str(i) for i in range(31)],
           "reduce_sectors":[31,93,215,245,246],"seed":"r7s3d1"}
        pilot={"plan":p,"status":"LEGACY_RESIDUAL_REVIEW_REQUIRED","actual_reduction_proven":False,
               "registry_mutated":False,"detail":{"guard":{"success":True,"reason":"kira_exit","kira_returncode":0},
               "count":31,"missing":[],"extra":p["residual"],"exact_set_match":False,
               "audit":{"explicit_rules":0,"unresolved":p["residual"],"proven":False}}}
        q=full_context_plan(p,pilot,255)
        self.assertEqual(q["mandatory"],p["mandatory"])
        self.assertEqual(q["seed"],"r9s4d2")
        self.assertEqual(q["reduce_sectors"],[255])
        pilot["detail"]["count"]=30
        with self.assertRaises(ValueError):full_context_plan(p,pilot,255)
    def test_scope(self):
        self.assertEqual(SETTINGS["Q01"][:2],(60,78))
        self.assertEqual(SETTINGS["Q02"][:2],(17,14))
        with self.assertRaises((ValueError,KeyError)):plan({},"Q02")
