"""Q23 promotion verification and scoped deferral migration."""
import unittest
from datetime import datetime
from examples import three_loop_stage5a_registration as prev
from examples import three_loop_stage5a_promotion_preflight as pre
from examples import three_loop_stage4_promotion_review as v
from three_loop.master_basis_batch import atomic_json
from three_loop.canonical_family_registry import _master_basis_id

c=pre.c
F="Q23_full"
BASIS="Q23_final159"
REPORT_SHA="eee0c99345c419a8514b9d123ae7162687b85506009525379c0045d8a3918b18"
BEFORE=set(prev.REMAINING)
AFTER=BEFORE-{F}

def migrated(ledger,stamp):
    v.require(set(ledger["active"])==BEFORE,"Unexpected active ledger")
    result={**ledger,"active":dict(ledger["active"]),"history":list(ledger["history"])}
    old=result["active"].pop(F)
    result["history"].append({"family":F,"action":"release","previous":old,
        "event_time":stamp,"reason":"registered after Q23 refinement evidence verification",
        "master_basis_id":BASIS,"promotion_report_sha256":REPORT_SHA})
    return result

class RegistrationTests(unittest.TestCase):
    def test_ids(self):
        for f,b in (pre.LEGACY|pre.NEW|prev.EXPECTED|{F:BASIS}).items():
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
        report=c.AUDIT_DIR/"three_loop_q23_stage5_refinement_review.json"
        v.require(v.digest(report)==REPORT_SHA,"Q23 report changed")
        prior=v.load(report)
        v.require(prior["status"]=="READY_EVIDENCE_MATCH" and prior["family"]==F and prior["basis_id"]==BASIS and prior["master_count"]==159,"Report identity")
        actual=v.verify_ready(F,c._promotion_ready_path(F))
        v.require(all(actual[k]==prior[k] for k in ("basis_id","master_count","proof_mode")) and pre.evidence(actual)==pre.evidence(prior) and len(prior["evidence"])==16,"Q23 evidence changed")
        # Independently check prior Stage5-A ledger migration and preserve it.
        oldbackup=c.AUDIT_DIR/"three_loop_stage5a_deferral_ledger_before.json"
        original=pre.r.load_original(c.AUDIT_DIR/pre.r.REPORT)[0]
        v.require(v.digest(oldbackup)==original["ledger_sha256"],"Stage5-A original ledger changed")
        base=v.load(oldbackup)
        ledger=c._load_deferred()
        backup=c.AUDIT_DIR/"three_loop_q23_deferral_ledger_before.json"
        before=v.load(backup) if backup.exists() else ledger
        v.require(set(before["active"])==BEFORE and before["active"]=={f:base["active"][f] for f in BEFORE},"Stage5-A active scope")
        v.require(before["history"][:-3]==base["history"] and len(before["history"])==len(base["history"])+3,"Stage5-A history mismatch")
        for event,(f,b) in zip(before["history"][-3:],prev.EXPECTED.items()):
            v.require(event["family"]==f and event["action"]=="release" and event["previous"]==base["active"][f] and event["master_basis_id"]==b and event["promotion_report_sha256"]==prev.REPORT_SHA,"Stage5-A history event mismatch")
        s=pre.build_master_basis_schedule(pre.load_topologies())
        v.require(s["audit_pass"] and s["canonical_family_count"]==45 and {x["canonical_family_id"]:x["master_basis_id"] for x in s["completed"]}==pre.LEGACY|pre.NEW|prev.EXPECTED|{F:BASIS} and {x["canonical_family_id"] for x in s["schedule"]}==AFTER and s["complete_diagram_coverage"]==68 and s["pending_diagram_coverage"]==4,"Registry schedule mismatch")
        if set(ledger["active"])==BEFORE:
            v.require(ledger==before,"Backup differs")
            if not backup.exists():
                with backup.open("xb") as f:f.write(c.DEFERRED_PATH.read_bytes())
            v.require(v.load(backup)==ledger,"Backup verification failed")
            atomic_json(c.DEFERRED_PATH,migrated(ledger,datetime.now().astimezone().isoformat()))
        else:v.require(set(ledger["active"])==AFTER and backup.is_file(),"Unexpected active ledger")
        new=c._load_deferred()
        v.require(new["active"]=={f:before["active"][f] for f in AFTER} and new["history"][:-1]==before["history"] and len(new["history"])==len(before["history"])+1,"Q23 migration mismatch")
        event=new["history"][-1]
        v.require(event["family"]==F and event["action"]=="release" and event["previous"]==before["active"][F] and event["master_basis_id"]==BASIS and event["promotion_report_sha256"]==REPORT_SHA,"Q23 event mismatch")
        print("Q23_REGISTERED_EVIDENCE_MATCH",F,BASIS,flush=True)
        print("Q23_REGISTRATION_VERIFIED 42/45; 68/72 diagrams; 3 deferred",flush=True)

if __name__=="__main__":
    if not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RegistrationTests)).wasSuccessful():
        raise SystemExit(1)
    main()
