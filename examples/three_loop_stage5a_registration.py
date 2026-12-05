"""Verify Stage5-A registry and reconcile only the three promoted deferrals."""
import unittest
from datetime import datetime
from examples import three_loop_stage5a_promotion_preflight as pre
from examples import three_loop_stage4_promotion_review as v
from three_loop.master_basis_batch import atomic_json
from three_loop.canonical_family_registry import _master_basis_id

c=pre.c
EXPECTED=pre.EXPECTED
REMAINING=pre.REMAINING
REPORT_SHA="fe590e61fe80536e93b1847055e271c598de47c882c1de109c3f9cd85244a8aa"

def migrated(ledger,stamp):
    v.require(set(ledger["active"])==set(EXPECTED)|REMAINING,"Unexpected active ledger")
    result={**ledger,"active":dict(ledger["active"]),"history":list(ledger["history"])}
    for family,basis in EXPECTED.items():
        old=result["active"].pop(family)
        result["history"].append({"family":family,"action":"release","previous":old,
            "event_time":stamp,"reason":"registered after Stage5-A evidence verification",
            "master_basis_id":basis,"promotion_report_sha256":REPORT_SHA})
    return result

class RegistrationTests(unittest.TestCase):
    def test_ids(self):
        for family,basis in (pre.LEGACY|pre.NEW|EXPECTED).items():
            self.assertEqual(_master_basis_id(family),basis)
        for family in REMAINING|{"unknown_full"}:
            self.assertIsNone(_master_basis_id(family))
        self.assertEqual(sum(int(x.split("_final")[1]) for x in EXPECTED.values()),297)
    def test_migration(self):
        ledger={"schema_version":1,"active":{f:{"reason":"test"} for f in set(EXPECTED)|REMAINING},"history":[]}
        result=migrated(ledger,"test")
        self.assertEqual(set(result["active"]),REMAINING)
        self.assertEqual(len(result["history"]),3)
        self.assertEqual(len(ledger["active"]),7)
        self.assertEqual(ledger["history"],[])

def main():
    with c._controller_lock():
        c._cache_registry_once()
        report=c.AUDIT_DIR/"three_loop_stage5a_promotion_preflight.json"
        v.require(v.digest(report)==REPORT_SHA,"Promotion report changed")
        d=v.load(report)
        v.require(d["status"]=="READY_FOR_REGISTRY_REVIEW_NOT_REGISTERED" and
                  {r["family"]:r["basis_id"] for r in d["families"]}==EXPECTED,"Report scope")
        s=pre.build_master_basis_schedule(pre.load_topologies())
        v.require(s["audit_pass"] and s["canonical_family_count"]==45 and
                  {x["canonical_family_id"]:x["master_basis_id"] for x in s["completed"]}==pre.LEGACY|pre.NEW|EXPECTED and
                  {x["canonical_family_id"] for x in s["schedule"]}==REMAINING and
                  s["complete_diagram_coverage"]==67 and s["pending_diagram_coverage"]==5,"Registry schedule mismatch")
        for prior in d["families"]:
            family=prior["family"]
            current=v.verify_ready(family,c._promotion_ready_path(family))
            v.require(all(current[k]==prior[k] for k in ("basis_id","master_count","proof_mode")) and
                      pre.evidence(current)==pre.evidence(prior),"Evidence changed: "+family)
            print("STAGE5_REGISTERED_EVIDENCE_MATCH",family,current["basis_id"],flush=True)
        ledger=c._load_deferred()
        backup=c.AUDIT_DIR/"three_loop_stage5a_deferral_ledger_before.json"
        if set(ledger["active"])==set(EXPECTED)|REMAINING:
            v.require(v.digest(c.DEFERRED_PATH)==d["ledger_sha256"],"Original ledger changed")
            if not backup.exists():
                with backup.open("xb") as f:f.write(c.DEFERRED_PATH.read_bytes())
            v.require(v.digest(backup)==d["ledger_sha256"],"Backup mismatch")
            atomic_json(c.DEFERRED_PATH,migrated(ledger,datetime.now().astimezone().isoformat()))
        else:
            v.require(set(ledger["active"])==REMAINING,"Unexpected active ledger")
        v.require(v.digest(backup)==d["ledger_sha256"],"Backup mismatch")
        old=v.load(backup);new=c._load_deferred()
        v.require(set(new["active"])==REMAINING and
                  new["active"]=={f:old["active"][f] for f in REMAINING} and
                  new["history"][:-3]==old["history"] and len(new["history"])==len(old["history"])+3,"Migration mismatch")
        for event,(family,basis) in zip(new["history"][-3:],EXPECTED.items()):
            v.require(event["family"]==family and event["action"]=="release" and
                      event["previous"]==old["active"][family] and event["master_basis_id"]==basis and
                      event["promotion_report_sha256"]==REPORT_SHA,"Migration event mismatch")
        print("STAGE5_REGISTRATION_VERIFIED 41/45; 67/72 diagrams; 4 deferred",flush=True)

if __name__=="__main__":
    if not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RegistrationTests)).wasSuccessful():
        raise SystemExit(1)
    main()
