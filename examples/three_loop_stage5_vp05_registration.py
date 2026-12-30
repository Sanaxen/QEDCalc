"""Complete VP05's user-authorized, distinct operational registration."""
from datetime import datetime
from pathlib import Path
from three_loop import vp05_registration_policy as p
from three_loop import vp03_operational_review_policy as vp03

def write_new_json(path,payload):
    from three_loop.master_basis_batch import atomic_json
    if path.exists():
        p.require(p.read(path)==payload,"Existing artifact differs: "+str(path))
    else:
        atomic_json(path,payload)
        p.require(p.read(path)==payload,"Artifact reread failed: "+str(path))

def main():
    from examples import three_loop_master_basis_batch_controller as c
    from examples import three_loop_stage4_promotion_review as v
    from examples import test_three_loop_stage4_registration as ids
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop import master_basis_api as api
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    from three_loop.master_basis_batch import atomic_json
    with c._controller_lock():
        no_wsl_solver_or_guard()
        c._cache_registry_once()
        root=c.ROOT.resolve()
        ledger=p.scoped(root,p.LEDGER_REL);backup=root/p.BACKUP_REL
        p.require(c.DEFERRED_PATH.resolve()==ledger,"Wrong deferral ledger")
        # Preserve the audited original ledger before any mutation. Replays
        # after successful migration rebind only this historical pin to backup.
        prior_path=p.ledger_evidence(root)
        before=p.read(prior_path)
        p.require(set(before["active"])=={p.FAMILY},"Original VP05 deferral scope")
        report,source,_=p.verify_report(root)
        if not backup.exists():
            p.require(p.sha(ledger)==p.LEDGER_SHA,"Original ledger changed")
            with backup.open("xb") as f:f.write(ledger.read_bytes())
        p.require(p.sha(backup)==p.LEDGER_SHA and p.read(backup)==before,"Backup mismatch")
        expected=ids.LEGACY|ids.NEW|ids.STAGE5A|ids.STAGE5_Q23|ids.STAGE5_Q30|ids.STAGE5_LBL02|ids.STAGE5_VP05
        schedule=build_master_basis_schedule(load_topologies())
        completed={r["canonical_family_id"]:r for r in schedule["completed"]}
        p.require(schedule["audit_pass"] and schedule["canonical_family_count"]==45
                  and {f:r["master_basis_id"] for f,r in completed.items()}==expected
                  and schedule["master_basis_complete_family_count"]==45
                  and schedule["master_basis_pending_family_count"]==0 and not schedule["schedule"]
                  and schedule["complete_diagram_coverage"]==72 and schedule["pending_diagram_coverage"]==0
                  and not schedule["open_mathematical_reviews"],
                  "Registry schedule mismatch")
        p.require(set(completed[p.FAMILY]["confirmed_diagrams"])=={"VP05","VP06"}
                  and completed["VP03_full"]["master_basis_id"]=="VP03_final17","Diagram/review scope")
        _,audit=api._global_registry();registry=audit["canonical_registry"]
        p.require(registry[p.FAMILY]["master_basis_certification"]==p.metadata()
                  and registry["VP03_full"]["master_basis_certification"]==vp03.metadata(),
                  "Registry evidence/review metadata")
        ready=c._promotion_ready_path(p.FAMILY)
        write_new_json(ready,p.ready_payload(root,source))
        actual=v.verify_ready(p.FAMILY,ready)
        p.require(actual["basis_id"]==p.BASIS and actual["master_count"]==63
                  and actual["proof_mode"]==p.MODE and actual["standard_promotion_gate"] is False
                  and actual["global_independence_proven"] is False,"Stage4 alternative verification")
        curr=c._load_deferred()
        if set(curr["active"])=={p.FAMILY}:
            p.require(curr==before and p.sha(ledger)==p.LEDGER_SHA,"Ledger changed before migration")
            new=p.migrated(before,datetime.now().astimezone().isoformat())
            atomic_json(ledger,new)
        else:
            p.require(set(curr["active"])==set(),"Unexpected active families")
        # Verify exact scoped release and preserved historical pin. The old
        # review JSON is never edited to claim authorization or standard pass.
        p.require(p.ledger_evidence(root)==backup.resolve(),"Historical ledger binding")
        final=c._load_deferred()
        stamp=final["history"][-1]["event_time"]
        p.require(final==p.migrated(before,stamp) and not final["active"],"Deferral migration verification")
        artifact=c.AUDIT_DIR/"three_loop_vp05_registration_verified.json"
        payload={"status":"VP05_REGISTRATION_VERIFIED","family":p.FAMILY,"basis_id":p.BASIS,
                 "proof_mode":p.MODE,"alternative_policy_authorized":True,
                 "registered_families":45,"registered_diagrams":72,"deferred":0,"master_count":63,
                 "source_sha256":p.MASTER_SHA,"promotion_report_sha256":p.REPORT_SHA,
                 "ready_sha256":p.sha(ready),"ledger_before_sha256":p.LEDGER_SHA,
                 "ledger_after_sha256":p.sha(ledger),"registered_at":stamp,
                 "vp03_mathematical_review":"OPEN_S_BOUNDARY_20_EXTRA",
                 "legacy_unreaudited_families":["Q01_full","Q02_full","Q05_full","Q07_full","Q08_full","Q09_full","Q10_full"],
                 **p.LIMITATIONS}
        write_new_json(artifact,payload)
        print("VP05_REGISTERED_EVIDENCE_MATCH",p.FAMILY,p.BASIS,p.MODE,flush=True)
        print("VP03_HISTORICAL_REVIEW_NOTE S boundary 37, 20 extra; current operational review resolved separately",flush=True)
        print("VP05_REGISTRATION_REPORT",str(artifact),flush=True)
        print("VP05_REGISTRATION_VERIFIED 45/45; 72/72 diagrams; 0 deferred",flush=True)

if __name__=="__main__":main()
