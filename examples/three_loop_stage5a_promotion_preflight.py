"""Stage5-A promotion preflight; re-read actual completed boundary evidence."""
import json
from pathlib import Path
from examples import three_loop_stage5_recovery_run as r
from examples import three_loop_stage4_promotion_review as v
from examples.test_three_loop_stage4_registration import LEGACY,NEW
from three_loop.canonical_family_registry import _master_basis_id
from three_loop.integral_family_classification import load_topologies
from three_loop.master_basis_schedule import build_master_basis_schedule

c=r.c
EXPECTED={"Q21_full":"Q21_final43","Q27_full":"Q27_final121","Q29_full":"Q29_final133"}
REMAINING=set(r.pre.DEFERRED)-set(EXPECTED)

def check_schedule():
    s=build_master_basis_schedule(load_topologies())
    v.require(s["audit_pass"] and s["canonical_family_count"]==45,"Schedule audit")
    v.require({x["canonical_family_id"]:x["master_basis_id"] for x in s["completed"]}==LEGACY|NEW,"Existing registry mismatch")
    v.require({x["canonical_family_id"] for x in s["schedule"]}==r.pre.DEFERRED,"Pending scope mismatch")
    v.require(s["complete_diagram_coverage"]+s["pending_diagram_coverage"]==72,"Coverage mismatch")
    return s

def evidence(row):
    return {str(v.scoped(x["path"],c.ROOT/"output")):x["sha256"] for x in row["evidence"]}

def main():
    with c._controller_lock():
        c._cache_registry_once()
        original,rows=r.load_original(c.AUDIT_DIR/r.REPORT)
        v.require(v.digest(c.DEFERRED_PATH)==original["ledger_sha256"],"Ledger changed")
        v.require(set(c._load_deferred()["active"])==r.pre.DEFERRED,"Deferral scope changed")
        s=check_schedule()
        p=c.AUDIT_DIR/(r.RUN_ID+"_progress.json")
        progress=v.load(p)
        v.require(progress["source_sha256"]==r.REPORT_SHA and set(progress["families"])==set(r.pre.TARGETS),"Progress scope")
        out=[]
        for family,basis in EXPECTED.items():
            prior=progress["families"][family]
            v.require(prior["status"]=="READY_EVIDENCE_MATCH" and _master_basis_id(family) is None,"Unexpected family state")
            actual=v.verify_ready(family,c._promotion_ready_path(family))
            v.require(actual["basis_id"]==basis and actual["master_count"]==rows[family]["candidate_count"],"Basis mismatch")
            v.require(all(actual[k]==prior["verification"][k] for k in ("basis_id","master_count","proof_mode")) and evidence(actual)==evidence(prior["verification"]),"Saved evidence changed")
            pins=r.validate_original(rows[family],(c.ROOT/"output").resolve())
            projects=[Path(b["project"]) for b in rows[family]["boundaries"]]
            r.check_pins({p:h for p,h in pins.items() if not any(Path(p).is_relative_to(x) for x in projects)})
            for b in rows[family]["boundaries"]:
                project=Path(b["project"])
                r.verify_inputs(project,r.pinned_project_inputs(project,pins))
                v.require(r.completed(project),"Completion lost")
            out.append({"family":family,**actual})
            print("STAGE5_PROMOTION_EVIDENCE_MATCH",family,basis,flush=True)
        q=progress["families"]["Q23_full"]
        v.require(q["status"]=="CLOSURE_REVIEW" and v.digest(v.scoped(q["audit"],c.AUDIT_DIR))==q["audit_sha256"],"Q23 review changed")
        # Report only; source registry and local deferral ledger remain untouched.
        report=c.AUDIT_DIR/"three_loop_stage5a_promotion_preflight.json"
        data={"schema_version":1,"status":"READY_FOR_REGISTRY_REVIEW_NOT_REGISTERED",
              "source_progress_sha256":v.digest(p),"ledger_sha256":original["ledger_sha256"],
              "registered_before":38,"registered_after_proposed":41,
              "remaining":sorted(REMAINING),"families":out,
              "complete_diagram_coverage_before":s["complete_diagram_coverage"],
              "complete_diagram_coverage_after_proposed":s["complete_diagram_coverage"]+sum(len(r.api.build_family_spec(f).diagrams) for f in EXPECTED)}
        with report.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2)
        print("STAGE5_PROMOTION_PREFLIGHT_PASS",json.dumps({k:v for k,v in data.items() if k!="families"}),flush=True)
        print("STAGE5_PROMOTION_REPORT",report,flush=True)

if __name__=="__main__":
    main()
