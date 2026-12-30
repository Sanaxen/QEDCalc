import unittest
from examples.three_loop_stage5_legacy_evidence_review import completed_log, reported_masters
from examples.three_loop_stage5_legacy_residual_union import SETTINGS, plan, full_context_plan, q01_firefly_plan, jobs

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

    def test_q01_firefly_same_scope(self):
        from types import SimpleNamespace
        base=["m"+str(i) for i in range(60)]
        targets=["t"+str(i) for i in range(78)]
        front=["x"+str(i) for i in range(377)]
        p={"family":"Q01_full","preferred":base,"residual":targets,"mandatory":base+targets,
           "solver":"ordinary","seed":"r9s3d1","reduce_sectors":[63]}
        rules={k:{"terms":{base[0]:"1"}} for k in targets}
        for k in targets[15:]:rules[k]["terms"]={front[0]:"1"}
        rules[targets[-1]]["terms"]={k:"1" for k in front}
        old={"family":"Q01_full","plan":p,"status":"LEGACY_RESIDUAL_REVIEW_REQUIRED",
             "registry_mutated":False,"actual_reduction_proven":False,
             "detail":{"guard":{"success":True},"exact_set_match":True,"missing":[],"extra":[],
                       "audit":{"cycles":[],"missing_requested_rules":[],"rules":rules,"unresolved":front}}}
        q=q01_firefly_plan(p,old)
        self.assertEqual(q["mandatory"],p["mandatory"])
        self.assertEqual(q["reduce_sectors"],p["reduce_sectors"])
        self.assertEqual(q["seed"],p["seed"])
        spec=SimpleNamespace(family_id="Q01_full",top_sector=511)
        self.assertIn("run_firefly: true",jobs(spec,q))
        self.assertIn("kira2form",jobs(spec,q))
        self.assertIn("run_firefly: false",jobs(spec,p))
        rules[targets[0]]["terms"]={front[0]:"1"}
        with self.assertRaises(ValueError):q01_firefly_plan(p,old)
