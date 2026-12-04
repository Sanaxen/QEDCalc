"""Inspect five historical scope mismatches without modifying evidence."""
from __future__ import annotations
import json
import time
from collections import Counter
from examples import three_loop_stage4_promotion_review as review
from examples import three_loop_master_basis_batch_controller as c
from examples import three_loop_master_basis_candidate_closure as cc
from examples import three_loop_stage4_legacy_review as legacy
from examples.three_loop_master_basis_candidate_closure_reaudit import _completed_kira_log
from three_loop import master_basis_api as api

TARGETS = {"Q13_full","Q16_full","Q18_full","Q20_full","Q24_full"}

def compare_scope(targets, masters, union):
    t, m, u = set(targets), set(masters), set(union)
    return {"counts":{"targets":len(t),"candidate":len(m),"union":len(u),
                      "union_plus_candidate":len(m|u)},
            "matches_candidate":t==m,"matches_union_plus_candidate":t==m|u,
            "missing_candidate":sorted(m-t),"extra_vs_candidate":sorted(t-m),
            "missing_union_plus_candidate":sorted((m|u)-t),
            "extra_vs_union_plus_candidate":sorted(t-(m|u))}

def inspect(family, registered):
    output = (c.ROOT/"output").resolve()
    root = c.AUDIT_DIR.resolve()
    paths = {}
    def read(label,path,scope=root):
        p = review.scoped(path,scope)
        paths[label] = p
        return review.load(p)
    def integrals(label,path,scope=output):
        p = review.scoped(path,scope)
        paths[label] = p
        return cc._read_integrals(p,family)
    r = read("ready",c._promotion_ready_path(family))
    review.require(r["family"]==family and r["proposed_master_basis_id"]==registered,
                   "Ready identity mismatch")
    a = read("proof",r["proof_audit"])
    baseline = api.build_family_spec(family).baseline_seed
    solver = "masters" if family in legacy.MASTERS else "firefly"
    review.require(a["family"]==family and a["solver"]==solver
                   and a["baseline_seed"]==baseline.tag,"Proof identity mismatch")
    envelope = cc._parse_seed(a["candidate_envelope"])
    stem = cc._stem(family,solver,baseline,envelope)
    m = read("manifest",root/(stem+"_manifest.json"))
    u = read("union_audit",a["union_reduction_audit"])
    candidate = integrals("candidate",r["master_basis_source"])
    union = integrals("union_targets",a["source_union_target_file"])
    targets = m["closure_targets"]
    result = compare_scope(targets,candidate,union)
    result.update(family=family,basis_id=registered,solver=solver,
                  proof_mode=r["proof_mode"],union_stage=u.get("stage"),
                  manifest_mode=m.get("closure_mode"),audit_mode=a.get("closure_mode"),
                  manifest_target_count=m.get("closure_target_count"),
                  audit_target_count=a.get("closure_target_count"),
                  duplicate_targets=len(targets)-len(set(targets)),
                  union_metadata={k:v for k,v in u.items() if k not in
                    ("candidate_masters","mandatory_targets")},
                  candidate_keys=candidate,union_keys=union,closure_keys=targets)
    parent_key = "refined_from_closure_audit" if solver=="masters" else "refined_from_reaudit"
    if u.get(parent_key):
        try:
            p = read("parent_audit",u[parent_key])
            result["parent"] = {k:p.get(k) for k in ("family","solver","baseline_seed",
                "candidate_envelope","candidate_master_count","candidate_master_file",
                "source_union_target_file","closure_target_count","closure_mode")}
            result["parent"]["selected_rows"] = [x for x in p.get("boundary_rows",[])
                       if x.get("seed")==u.get("refined_from_boundary_seed")]
        except Exception as exc:
            result["parent_error"]=str(exc)
    rows=[]
    for seed in envelope.one_axis_extensions():
        row={"seed":seed.tag}
        try:
            project=review.scoped(cc._project(family,solver,baseline,seed),output)
            mandatory=integrals(seed.tag+"_mandatory",project/cc.MANDATORY_NAME,project)
            row["mandatory_vs_manifest"]={"missing":sorted(set(targets)-set(mandatory)),
                                          "extra":sorted(set(mandatory)-set(targets))}
            path,actual,mode=api.find_or_infer_masters(project,family,mandatory_targets=mandatory)
            paths[seed.tag+"_masters"]=review.scoped(path,project)
            row.update(master_source_mode=mode,master_count=len(set(actual)),
                       missing_candidate=sorted(set(candidate)-set(actual)),
                       extra_masters=sorted(set(actual)-set(candidate)))
            receipt=project/"standard_guard_exit.json"
            if receipt.exists():
                g=read(seed.tag+"_receipt",receipt,project)
                row["completion"]={"success":g.get("success"),"reason":g.get("reason"),
                                   "kira_returncode":g.get("kira_returncode")}
            else:
                log,ok,note=_completed_kira_log(project)
                if log is not None:
                    paths[seed.tag+"_log"]=review.scoped(log,project)
                row["completion"]={"historical_log":ok,"note":note}
        except Exception as exc:
            row["error"]=str(exc)
        rows.append(row)
    result["boundaries"]=rows
    result["evidence"]=[{"label":k,"path":str(p),"sha256":review.digest(p)}
                        for k,p in paths.items()]
    result["status"]="DIAGNOSTIC_NOT_PROMOTION"
    return result

def main():
    with c._controller_lock():
        prior=review.load(c.AUDIT_DIR/"three_loop_stage4_legacy_review_1796423591107387000.json")
        targets={r["family"] for r in prior["families"] if r["status"]=="REVIEW_REQUIRED"
                 and r.get("reason")=="Closure target scope mismatch"}
        review.require(targets==TARGETS,"Unexpected prior failure scope")
        c._cache_registry_once()
        _,audit=api._global_registry()
        rows=[]
        for family in sorted(TARGETS):
            try:
                registered=audit["canonical_registry"][family]["master_basis_id"]
                review.require(bool(registered),"Missing registration")
                row=inspect(family,registered)
            except Exception as exc:
                row={"family":family,"status":"DIAGNOSTIC_ERROR","reason":str(exc)}
            rows.append(row)
            summary={k:row.get(k) for k in ("family","status","reason","union_stage",
                "counts","matches_candidate","matches_union_plus_candidate")}
            summary["boundaries"]=[{"seed":x["seed"],"error":x.get("error"),
                "mandatory_missing":len(x.get("mandatory_vs_manifest",{}).get("missing",[])),
                "mandatory_extra":len(x.get("mandatory_vs_manifest",{}).get("extra",[])),
                "master_count":x.get("master_count"),
                "missing_candidate":len(x.get("missing_candidate",[])),
                "extra_masters":len(x.get("extra_masters",[])),
                "completion":x.get("completion")} for x in row.get("boundaries",[])]
            print("STAGE4_SCOPE_DIAGNOSTIC",json.dumps(summary,ensure_ascii=False),flush=True)
        path=c.AUDIT_DIR/f"three_loop_stage4_scope_diagnostic_{time.time_ns()}.json"
        with path.open("x",encoding="utf-8") as f:
            json.dump({"schema_version":1,"status":"DIAGNOSTIC_NOT_PROMOTION",
                       "families":rows,"counts":dict(Counter(x["status"] for x in rows))},
                      f,indent=2,ensure_ascii=False)
        print("STAGE4_SCOPE_REPORT",path,flush=True)
        return 2 if any(x["status"]=="DIAGNOSTIC_ERROR" or any("error" in b for b in
                      x.get("boundaries",[])) for x in rows) else 0

if __name__=="__main__":
    raise SystemExit(main())
