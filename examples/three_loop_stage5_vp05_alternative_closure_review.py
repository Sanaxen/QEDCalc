"""Read-only VP05 alternative finite-seed evidence review, NOT promotion.

Recheck actual masters, inputs, guard receipts and historical evidence. Do
not treat nested truncated seeding as completion of an untruncated job.
"""
import collections
import json
import sys
import time
from pathlib import Path
from examples import three_loop_stage5_vp05_s_truncated_union as s
from examples import three_loop_stage5_vp05_closure_target_linkage as link

STATUS="VP05_ALTERNATIVE_CLOSURE_EVIDENCE_REVIEW_NOT_PROMOTION"
WIDER_REPORT=s.ROOT/"vp05_stage5_s_truncated_union"/"report_1798595761855368600.json"
WIDER_REPORT_SHA="a235bafac7901f5f59a2055a6847f087b99f08a972c2602f75f8277336c0f2fc"
WIDER_GUARD_SHA="5735624fc0841f006e49d88e497f27065bdb48e40e0cca5114d3619c58e6de1c"
WIDER_LOG_SHA="73bebe2b2d1d21a3d1c23e3644e2b24f30f08e3fe4bb1d01e6b182f577d29c74"
STOP_SHA="29531f453f3e2e6616f71613f9cefd35c113989d32fa1536b6479a0c8d952e4d"
require=s.require

def validate_match(report,item,detail,guard_sha,log_sha):
    require(report["status"]==s.STATUS and report["state"]=="COMPLETED"
            and report["plan"]==item and report["detail"]==detail
            and report["synthetic_master_list"] is False
            and report["full_closure_proven"] is report["promotion_ready"] is False
            and report["formal_s_retention"]==0,"Trial report identity")
    q=detail["guard"]
    require(q["success"] is True and q["reason"]=="kira_exit" and q["kira_returncode"]==0
            and q["mirror_failures"]==0,"Trial guard")
    require(detail["actual_count"]==63 and detail["exact_set_match"] is True
            and detail["missing"]==detail["extra"]==[]
            and detail["master_sha256"]==s.REFINED_MASTER_SHA
            and detail["guard_sha256"]==guard_sha and detail["log_sha256"]==log_sha,
            "Actual master set/digest mismatch")

def inventory(pre,masters,targets):
    from examples import three_loop_stage5_vp05_global_closure_preaudit as pa
    require(len(masters)==63 and len(targets)==530 and masters<=targets,"Target scope")
    require(pre["status"]==pa.STATUS and pre["mandatory_target_count"]==pre["mandatory_covered"]==78
            and pre["union_target_count"]==530 and pre["union_covered"]==96
            and pre["full_closure_proven"] is False,"Preaudit identity")
    rows={link.key(x["target"]):x for x in pre["targets"]}
    require(len(pre["targets"])==len(rows)==530 and set(rows)==targets,"Target membership")
    required={k for k in targets if link.sector(k) in pa.COUNTS}
    require(len(required)==78 and collections.Counter(map(link.sector,required))==pa.COUNTS,
            "Mandatory S slice")
    direct={k for k,row in rows.items() if row["rule"] is not None}
    require(len(direct)==96 and required<=direct and targets-direct==link.keys(pre["union_unlinked"]),
            "Exact link membership")
    for k in direct:
        row=pa.exact_decode(rows[k]["rule"])
        require(set(row)<=masters and (k not in masters or row=={k:pa.F.one}),"Exact rule scope")
    return {"mandatory_s_exact":78,"mandatory_s_sectors":14,"union_targets":530,
            "union_direct_links":96,"union_without_explicit_coefficient_links":434}

def run():
    from examples import three_loop_master_basis_batch_controller as c
    from examples import three_loop_master_basis_candidate_closure as cc
    from examples import three_loop_stage5_vp05_legacy_boundary as legacy
    from examples import three_loop_stage5_vp05_s_trial as trial
    from examples import three_loop_stage5_vp05_203_conditional_angular as g
    from three_loop import master_basis_api as api
    from three_loop.master_basis_batch import atomic_json
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    start=time.monotonic();g.j.check_host();s.no_wsl_solver_or_guard()
    c._cache_registry_once()
    require(set(c.execution_families())==set(c._load_deferred()["active"])=={s.F}
            and not c._promotion_ready_path(s.F).exists(),"Registry scope")
    pins={}
    def load(path,h=None):return s.read(link.bind(pins,path,h))
    pre=load(s.PRE,s.PINS[s.PRE]);a=load(s.ANCESTRY,s.PINS[s.ANCESTRY])
    m=load(s.MANIFEST,s.MANIFEST_SHA)
    du=load(s.DUAL,s.PINS[s.DUAL])
    require(a["historical_union_refinement_chain_consistent"] is True and a["chain_issues"]==[]
            and a["r_historical_set_match"] is a["d_guarded_isolated_set_match"] is True
            and a["formal_s_retention"]==0 and a["full_closure_proven"] is False,"Ancestry scope")
    require(du["formal_sector_local_dual_rank"]==46
            and du["sector_local_ibp_compatibility_verified"] is True
            and du["global_independence_proven"] is False,"Dual receipt scope")
    masters=link.keys(m["candidate_masters"])
    require(masters==link.keys(m["closure_targets"]),"Manifest scope")
    target_path=link.bind(pins,Path(m["source_union_target_file"]))
    targets=link.keys(cc._read_integrals(target_path,s.F))
    inv=inventory(pre,masters,targets)
    # Recheck all historical exact source pins, not merely summary flags.
    for receipt in (pre,a):
        for path,h in receipt["evidence"].items():
            p=str(link.scoped(path))
            require(p not in pins or pins[p]==h,"Historical pin conflict")
            pins[p]=h
    print("VP05_ALTERNATIVE_HISTORICAL_PINS",len(pins),flush=True)
    g.b.r.check_pins(pins)
    # Actual R/D sources independently checked again; R is historical,
    # D is guarded but isolated, neither is a fabricated canonical receipt.
    p=load(link.PREFLIGHT,link.PREFLIGHT_SHA)
    hist=load(legacy.c.AUDIT_DIR/trial.REPORT,trial.SHA)
    rows={x["seed"]:x for x in hist["rows"]}
    rr=rows["r9s5d2"]
    rp=link.bind(pins,rr["master_source"])
    require(rr["status"]=="HISTORICAL_SET_MATCH_REVIEW" and rr["manifest_match"] is True
            and link.keys(cc._read_integrals(rp,s.F))==masters,"Actual R set")
    for path,h in trial.audit_d(s.ROOT.resolve(),p,rows).items():link.bind(pins,path,h)
    stopped=load(s.ROOT/"kira_vp05_full_stage5_s_trial_r8s6d2"/"standard_guard_exit.json",STOP_SHA)
    require(stopped["success"] is False and stopped["reason"]=="host_stop","Original S stop")
    # Reconstruct exact trial plans from historical union, observed extras,
    # and nested cap changes. Read each actual master file from the host.
    base=s.plan(targets,masters)
    st,detail=s.state(s.PROJECT,base,api)
    require(st=="COMPLETED","Baseline trial state")
    caps=s.verified_refinement(base,detail)
    base_report=load(s.PRIOR_REPORT)
    require(base_report["plan"]==base and base_report["detail"]==detail,"Baseline trial report")
    refined=s.plan(targets,masters,caps)
    wider,increased=s.wider_plan(refined,targets,masters)
    results=[]
    for project,item,report_path,report_sha,guard_sha,log_sha in (
        (s.REFINED_PROJECT,refined,s.REFINED_REPORT,s.REFINED_REPORT_SHA,s.REFINED_GUARD_SHA,s.REFINED_LOG_SHA),
        (s.WIDER_PROJECT,wider,WIDER_REPORT,WIDER_REPORT_SHA,WIDER_GUARD_SHA,WIDER_LOG_SHA)):
        st,detail=s.state(project,item,api)
        require(st=="COMPLETED","S trial state")
        report=load(report_path,report_sha)
        validate_match(report,item,detail,guard_sha,log_sha)
        for f,h in ((Path(detail["master_source"]),s.REFINED_MASTER_SHA),
                    (project/s.LOG,log_sha),(project/"standard_guard_exit.json",guard_sha)):
            link.bind(pins,f,h)
        for f in (*s.INPUTS,s.INPUT_RECEIPT):link.bind(pins,project/f)
        for path,h in report["evidence"].items():
            p=str(link.scoped(path));require(p not in pins or pins[p]==h,"S trial pin conflict")
            pins[p]=h
        results.append(dict(l=item["l"],actual_count=63,missing=0,extra=0,
                            master_source=detail["master_source"],master_sha256=detail["master_sha256"],
                            guard_sha256=guard_sha,log_sha256=log_sha,report_sha256=report_sha,
                            report=str(report_path),project=str(project)))
    require(len(increased)==200 and wider["truncated_seed_estimate"]==1064462,"Nested cap scope")
    g.b.r.check_pins(pins)
    payload=dict(status=STATUS,family=s.F,baseline_seed="r8s3d0",candidate_envelope="r8s5d2",
                 proposed_basis_id="VP05_final63",candidate_count=63,inventory=inv,
                 r_historical_actual_set_match=True,d_guarded_isolated_actual_set_match=True,
                 nested_s_actual_set_match=True,expanded_sector_caps=len(increased),
                 s_trials=results,proposed_master_source=results[-1]["master_source"],
                 proposed_master_sha256=s.REFINED_MASTER_SHA,
                 sector_local_dual_rank=46,standard_gates=pre["standard_gates"],
                 original_standard_s_guard=stopped,formal_s_retention=0,
                 full_closure_proven=False,global_independence_proven=False,
                 standard_promotion_gate=False,alternative_evidence_verified=True,
                 alternative_policy_authorized=False,promotion_ready=False,
                 production_inserted=False,evidence=pins,elapsed_s=time.monotonic()-start)
    dest=s.ROOT/"vp05_stage5_alternative_closure_review";dest.mkdir(exist_ok=True)
    out=dest/f"report_{time.time_ns()}.json";atomic_json(out,payload)
    print(STATUS,json.dumps({"path":str(out),"candidate_count":63,"inventory":inv,
          "r":63,"d":63,"s_l4":63,"s_l2":63,"same_master_sha256":s.REFINED_MASTER_SHA,
          "pins":len(pins),"standard_promotion_gate":False,"alternative_policy_authorized":False,
          "elapsed_s":payload["elapsed_s"]}),flush=True)
    return 0

def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    with _controller_lock():return run()

if __name__=="__main__":raise SystemExit(main())
