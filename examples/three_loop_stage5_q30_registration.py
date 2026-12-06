"""Q30 promotion verification and scoped deferral migration."""
import unittest
from datetime import datetime
from examples import three_loop_stage5a_registration as prev
from examples import three_loop_stage5_q23_registration as q23
from examples import three_loop_stage5_q30_expanded as ex
from examples import three_loop_stage5a_promotion_preflight as pre
from examples import three_loop_stage4_promotion_review as v
from three_loop.master_basis_batch import atomic_json
from three_loop.canonical_family_registry import _master_basis_id

c=pre.c
F="Q30_full"
BASIS="Q30_final63"
REPORT_SHA="a11cc14f2bc55625779e2c447a5ad612e7d5f007cbdc43f11a2a8f6ce68907a4"
BEFORE=set(q23.AFTER)
AFTER=BEFORE-{F}

def migrated(ledger,stamp):
    v.require(set(ledger["active"])==BEFORE,"Unexpected active ledger")
    result={**ledger,"active":dict(ledger["active"]),"history":list(ledger["history"])}
    old=result["active"].pop(F)
    result["history"].append({"family":F,"action":"release","previous":old,
        "event_time":stamp,"reason":"registered after Q30 refinement evidence verification",
        "master_basis_id":BASIS,"promotion_report_sha256":REPORT_SHA})
    return result

class RegistrationTests(unittest.TestCase):
    def test_ids(self):
        for f,b in (pre.LEGACY|pre.NEW|prev.EXPECTED|{q23.F:q23.BASIS,F:BASIS}).items():
            self.assertEqual(_master_basis_id(f),b)
        for f in AFTER|{"unknown_full"}:self.assertIsNone(_master_basis_id(f))
    def test_migration(self):
        ledger={"schema_version":1,"active":{f:{"reason":"test"} for f in BEFORE},"history":[{"prior":1}]}
        result=migrated(ledger,"test")
        self.assertEqual(set(result["active"]),AFTER)
        self.assertEqual(result["history"][:-1],ledger["history"])
        self.assertEqual(result["history"][-1]["previous"],ledger["active"][F])
        self.assertEqual(set(ledger["active"]),BEFORE)

def main():
    with c._controller_lock():
        c._cache_registry_once()
        report=c.AUDIT_DIR/"three_loop_q30_stage5_refinement_review.json"
        v.require(v.digest(report)==REPORT_SHA,"Q30 report changed")
        prior=v.load(report)
        v.require(prior["status"]=="READY_EVIDENCE_MATCH" and prior["family"]==F and prior["basis_id"]==BASIS and prior["master_count"]==63,"Report identity")
        actual=v.verify_ready(F,c._promotion_ready_path(F))
        v.require(all(actual[k]==prior[k] for k in ("basis_id","master_count","proof_mode")) and pre.evidence(actual)==pre.evidence(prior) and len(prior["evidence"])==16,"Q30 evidence changed")
        diagnostic=c.AUDIT_DIR/ex.REPORT
        v.require(v.digest(diagnostic)==ex.SHA,"Original diagnostic changed")
        d=v.load(diagnostic)
        pre.r.check_pins(d["evidence"])
        parent_pins=v.load(c.AUDIT_DIR/"three_loop_q30_stage5_refinement_parent_pins.json")
        v.require(parent_pins["original_pins"]==d["evidence"],"Parent pins mismatch")
        pre.r.check_pins(parent_pins["evidence"])
        ledger=c._load_deferred()
        backup=c.AUDIT_DIR/"three_loop_q30_deferral_ledger_before.json"
        before=v.load(backup) if backup.exists() else ledger
        original_path=backup if backup.exists() else c.DEFERRED_PATH
        v.require(v.digest(original_path)==d["ledger_sha256"] and set(before["active"])==BEFORE,"Pre-Q30 ledger changed")
        s=pre.build_master_basis_schedule(pre.load_topologies())
        v.require(s["audit_pass"] and s["canonical_family_count"]==45 and {x["canonical_family_id"]:x["master_basis_id"] for x in s["completed"]}==pre.LEGACY|pre.NEW|prev.EXPECTED|{q23.F:q23.BASIS,F:BASIS} and {x["canonical_family_id"] for x in s["schedule"]}==AFTER and s["complete_diagram_coverage"]==69 and s["pending_diagram_coverage"]==3,"Registry schedule mismatch")
        if set(ledger["active"])==BEFORE:
            v.require(ledger==before,"Backup differs")
            if not backup.exists():
                with backup.open("xb") as f:f.write(c.DEFERRED_PATH.read_bytes())
            v.require(v.load(backup)==ledger,"Backup verification failed")
            atomic_json(c.DEFERRED_PATH,migrated(ledger,datetime.now().astimezone().isoformat()))
        else:v.require(set(ledger["active"])==AFTER and backup.is_file(),"Unexpected active ledger")
        new=c._load_deferred()
        v.require(new["active"]=={f:before["active"][f] for f in AFTER} and new["history"][:-1]==before["history"] and len(new["history"])==len(before["history"])+1,"Q30 migration mismatch")
        event=new["history"][-1]
        v.require(event["family"]==F and event["action"]=="release" and event["previous"]==before["active"][F] and event["master_basis_id"]==BASIS and event["promotion_report_sha256"]==REPORT_SHA,"Q30 event mismatch")
        print("Q30_REGISTERED_EVIDENCE_MATCH",F,BASIS,flush=True)
        print("Q30_REGISTRATION_VERIFIED 43/45; 69/72 diagrams; 2 deferred",flush=True)

if __name__=="__main__":
    if not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RegistrationTests)).wasSuccessful():
        raise SystemExit(1)
    main()
