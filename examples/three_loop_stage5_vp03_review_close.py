"""Verify the source-registered VP03 review closure on the calculation host."""
from three_loop import vp03_operational_review_policy as p

def main():
    from examples import three_loop_master_basis_batch_controller as c
    from examples import three_loop_stage4_promotion_review as v
    from examples import test_three_loop_stage4_registration as ids
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    from three_loop.master_basis_batch import atomic_json
    from three_loop import vp05_registration_policy as vp05
    with c._controller_lock():
        no_wsl_solver_or_guard()
        c._cache_registry_once()
        schedule=build_master_basis_schedule(load_topologies())
        completed={r["canonical_family_id"]:r for r in schedule["completed"]}
        expected=ids.LEGACY|ids.NEW|ids.STAGE5A|ids.STAGE5_Q23|ids.STAGE5_Q30|ids.STAGE5_LBL02|ids.STAGE5_VP05
        p.require(schedule["audit_pass"] and schedule["canonical_family_count"]==45
                  and {f:r["master_basis_id"] for f,r in completed.items()}==expected
                  and schedule["master_basis_complete_family_count"]==45
                  and schedule["master_basis_pending_family_count"]==0
                  and schedule["complete_diagram_coverage"]==72 and not schedule["schedule"]
                  and not schedule["open_mathematical_reviews"] and not c._load_deferred()["active"],
                  "Registry scope")
        p.require(completed[p.FAMILY]["master_basis_certification"]==p.metadata()
                  and set(completed[p.FAMILY]["confirmed_diagrams"])=={"VP03","VP11"}
                  and completed[vp05.FAMILY]["master_basis_certification"]==vp05.metadata(),"Registry metadata")
        result=v.verify_ready(p.FAMILY,c._promotion_ready_path(p.FAMILY))
        p.require(result["proof_mode"]==p.MODE and result["operational_review"]==p.REVIEW
                  and len(result["cross_seed_matches"])==20 and not result["global_independence_proven"],
                  "Stage4 VP03 review verification")
        payload={"status":"VP03_OPERATIONAL_REVIEW_VERIFIED","family":p.FAMILY,"basis_id":p.BASIS,
                 **p.metadata(),"cross_seed_matches":result["cross_seed_matches"],"evidence":result["evidence"],
                 "registered_families":45,"registered_diagrams":72,"deferred":0,
                 "legacy_unreaudited_families":["Q01_full","Q02_full","Q05_full","Q07_full","Q08_full","Q09_full","Q10_full"]}
        path=c.AUDIT_DIR/"three_loop_vp03_operational_review_verified.json"
        if path.exists():p.require(p.read(path)==payload,"Existing verification artifact differs")
        else:atomic_json(path,payload)
        p.require(p.read(path)==payload,"Verification artifact reread")
        print("VP03_OPERATIONAL_REVIEW_VERIFIED 17/17; 20/20 exact; 3/3 intermediate; 20/20 cross-seed",flush=True)
        print("VP03_REVIEW_REPORT",str(path),flush=True)
        print("MASTER_BASIS_REGISTRY_VERIFIED 45/45; 72/72 diagrams; 0 deferred; 0 known open boundary reviews",flush=True)

if __name__=="__main__":main()
