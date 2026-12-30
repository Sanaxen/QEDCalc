import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from three_loop import vp05_registration_policy as p
from three_loop.canonical_family_registry import _master_basis_id,_basis_review

def sample_report():
    return {"status":"VP05_ALTERNATIVE_CLOSURE_EVIDENCE_REVIEW_NOT_PROMOTION",
            "family":p.FAMILY,"proposed_basis_id":p.BASIS,"candidate_count":63,
            "baseline_seed":"r8s3d0","candidate_envelope":"r8s5d2","inventory":p.INVENTORY,
            "r_historical_actual_set_match":True,"d_guarded_isolated_actual_set_match":True,
            "nested_s_actual_set_match":True,"alternative_evidence_verified":True,
            "expanded_sector_caps":200,"sector_local_dual_rank":46,
            "alternative_policy_authorized":False,"promotion_ready":False,"production_inserted":False,
            **p.LIMITATIONS,"original_standard_s_guard":{"success":False},
            "proposed_master_sha256":p.MASTER_SHA,
            "s_trials":[{"l":l,"actual_count":63,"missing":0,"extra":0,"master_sha256":p.MASTER_SHA,
                         "guard_sha256":g,"log_sha256":k,"report_sha256":r}
                        for l,(_,g,k,_,r) in p.TRIALS.items()],
            "evidence":{str(i):"a"*64 for i in range(2112)}}

class RegistrationTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(_master_basis_id(p.FAMILY),p.BASIS)
        self.assertEqual(_master_basis_id("VP03_full"),"VP03_final17")
        from three_loop import vp03_operational_review_policy as vp03
        self.assertEqual(_basis_review("VP03_full")["master_basis_certification"],vp03.metadata())
        self.assertFalse(_basis_review(p.FAMILY)["master_basis_certification"]["full_closure_proven"])
        self.assertEqual(_basis_review("Q01_full"),{})
        self.assertIsNone(_master_basis_id("unknown_full"))

    def test_policy_report(self):
        r=sample_report();p.validate_summary(r)
        for field,value in (("full_closure_proven",True),("alternative_policy_authorized",True),
                            ("nested_s_actual_set_match",False),("candidate_count",64)):
            bad=copy.deepcopy(r);bad[field]=value
            with self.assertRaises(ValueError):p.validate_summary(bad)
        bad=copy.deepcopy(r);bad["s_trials"][0]["extra"]=1
        with self.assertRaises(ValueError):p.validate_summary(bad)

    def test_scoped_ledger_and_rerun(self):
        before={"schema_version":1,"active":{p.FAMILY:{"reason":"test"}},"history":[{"prior":1}]}
        after=p.migrated(before,"stamp")
        self.assertEqual(after["active"],{})
        self.assertEqual(after["history"][:-1],before["history"])
        self.assertEqual(set(before["active"]),{p.FAMILY})
        self.assertFalse(after["history"][-1]["standard_promotion_gate"])
        with tempfile.TemporaryDirectory() as d:
            import json
            root=Path(d);live=root/p.LEDGER_REL;backup=root/p.BACKUP_REL
            live.parent.mkdir(parents=True);live.write_text(json.dumps(before),encoding="utf-8")
            with patch.object(p,"LEDGER_SHA",p.sha(live)):
                self.assertEqual(p.ledger_evidence(root),live)
                backup.write_bytes(live.read_bytes())
                live.write_text(json.dumps(after),encoding="utf-8")
                self.assertEqual(p.ledger_evidence(root),backup)
                after["history"][-1]["global_independence_proven"]=True
                live.write_text(json.dumps(after),encoding="utf-8")
                with self.assertRaises(ValueError):p.ledger_evidence(root)

    def test_ready_limits(self):
        r=p.ready_payload(Path.cwd(),Path.cwd()/p.MASTER_REL)
        self.assertTrue(r["audit_pass"] and r["alternative_policy_authorized"])
        self.assertFalse(r["standard_promotion_gate"] or r["global_independence_proven"] or r["full_closure_proven"])
        self.assertEqual(r["proof_mode"],p.MODE)

if __name__=="__main__":unittest.main()
