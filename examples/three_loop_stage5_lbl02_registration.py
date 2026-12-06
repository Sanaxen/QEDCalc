"""LBL02 promotion verification and scoped deferral migration."""
import unittest
from datetime import datetime
from examples import three_loop_stage5a_registration as prev
from examples import three_loop_stage5_q23_registration as q23
from examples import three_loop_stage5_q30_registration as q30
from examples import three_loop_stage5_lbl02_refinement as ref
from examples import three_loop_stage5a_promotion_preflight as pre
from examples import three_loop_stage4_promotion_review as v
from three_loop.master_basis_batch import atomic_json
from three_loop.canonical_family_registry import _master_basis_id

c=pre.c
F="LBL02_full"
BASIS="LBL02_final204"
REPORT_SHA="13998f29c214e547a410f337d57f7248e29dfd0547b38c8f3b8730f1f2499b1c"
BEFORE=set(q30.AFTER)
AFTER=BEFORE-{F}

def migrated(ledger,stamp):
    v.require(set(ledger["active"])==BEFORE,"Unexpected active ledger")
    result={**ledger,"active":dict(ledger["active"]),"history":list(ledger["history"])}
    old=result["active"].pop(F)
    result["history"].append({"family":F,"action":"release","previous":old,
        "event_time":stamp,"reason":"registered after LBL02 refinement evidence verification",
        "master_basis_id":BASIS,"promotion_report_sha256":REPORT_SHA})
    return result

class RegistrationTests(unittest.TestCase):
    def test_ids(self):
        for f,b in (pre.LEGACY|pre.NEW|prev.EXPECTED|{q23.F:q23.BASIS,q30.F:q30.BASIS,F:BASIS}).items():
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
        report=c.AUDIT_DIR/"three_loop_lbl02_stage5_refinement_review.json"
        v.require(v.digest(report)==REPORT_SHA,"LBL02 report changed")
        prior=v.load(report)
        v.require(prior["status"]=="READY_EVIDENCE_MATCH" and prior["family"]==F and prior["basis_id"]==BASIS and prior["master_count"]==204,"Report identity")
        actual=v.verify_ready(F,c._promotion_ready_path(F))
        v.require(all(actual[k]==prior[k] for k in ("basis_id","master_count","proof_mode")) and pre.evidence(actual)==pre.evidence(prior) and len(prior["evidence"])==16,"LBL02 evidence changed")
        diagnostic=c.AUDIT_DIR/ref.REPORT
        v.require(v.digest(diagnostic)==ref.REPORT_SHA,"Original preflight changed")
        d=v.load(diagnostic)
        v.require(len(d["families"])==1 and d["families"][0]["family"]==F,"Preflight scope")
        pins={x["path"]:x["sha256"] for x in d["families"][0]["evidence"]}
        pre.r.check_pins(pins)
        parent_pins=v.load(c.AUDIT_DIR/"three_loop_lbl02_stage5_refinement_parent_pins.json")
        v.require(parent_pins["original_pins"]==pins,"Parent pins mismatch")
        pre.r.check_pins(parent_pins["evidence"])
        parent=c.AUDIT_DIR/"three_loop_lbl02_stage5_partial_refinement_parent.json"
        a=v.load(parent)
        v.require(a["status"]=="PARTIAL_PARENT_NOT_CLOSURE_PROOF" and a["audit_pass"] is False and a["stable_under_one_axis_extensions"] is False and a["preflight_sha256"]==ref.REPORT_SHA,"Partial parent misrepresented")
        ledger=c._load_deferred()
        backup=c.AUDIT_DIR/"three_loop_lbl02_deferral_ledger_before.json"
        before=v.load(backup) if backup.exists() else ledger
        original_path=backup if backup.exists() else c.DEFERRED_PATH
        v.require(v.digest(original_path)==d["ledger_sha256"] and set(before["active"])==BEFORE,"Pre-LBL02 ledger changed")
        s=pre.build_master_basis_schedule(pre.load_topologies())
        v.require(s["audit_pass"] and s["canonical_family_count"]==45 and {x["canonical_family_id"]:x["master_basis_id"] for x in s["completed"]}==pre.LEGACY|pre.NEW|prev.EXPECTED|{q23.F:q23.BASIS,q30.F:q30.BASIS,F:BASIS} and {x["canonical_family_id"] for x in s["schedule"]}==AFTER and s["complete_diagram_coverage"]==70 and s["pending_diagram_coverage"]==2,"Registry schedule mismatch")
        if set(ledger["active"])==BEFORE:
            v.require(ledger==before,"Backup differs")
            if not backup.exists():
                with backup.open("xb") as f:f.write(c.DEFERRED_PATH.read_bytes())
            v.require(v.load(backup)==ledger,"Backup verification failed")
            atomic_json(c.DEFERRED_PATH,migrated(ledger,datetime.now().astimezone().isoformat()))
        else:v.require(set(ledger["active"])==AFTER and backup.is_file(),"Unexpected active ledger")
        new=c._load_deferred()
        v.require(new["active"]=={f:before["active"][f] for f in AFTER} and new["history"][:-1]==before["history"] and len(new["history"])==len(before["history"])+1,"LBL02 migration mismatch")
        event=new["history"][-1]
        v.require(event["family"]==F and event["action"]=="release" and event["previous"]==before["active"][F] and event["master_basis_id"]==BASIS and event["promotion_report_sha256"]==REPORT_SHA,"LBL02 event mismatch")
        print("LBL02_REGISTERED_EVIDENCE_MATCH",F,BASIS,flush=True)
        print("LBL02_REGISTRATION_VERIFIED 44/45; 70/72 diagrams; 1 deferred",flush=True)

if __name__=="__main__":
    if not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RegistrationTests)).wasSuccessful():
        raise SystemExit(1)
    main()
