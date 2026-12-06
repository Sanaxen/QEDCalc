"""Read-only Q30 closure diagnosis. Never infer completion from partial masters."""
import json,time,shutil
from argparse import Namespace
from pathlib import Path
from examples import three_loop_stage5_recovery_run as r
from examples import three_loop_stage4_promotion_review as v
from examples import three_loop_stage5_q23_registration as reg
c,cc,api=r.c,r.cc,r.api
F="Q30_full"

def classify(candidate,actual):
    missing=sorted(candidate-actual);extra=sorted(actual-candidate)
    return {"missing":missing,"extra":extra,"master_count":len(actual),
            "relation":"EQUAL" if not missing and not extra else
            "STRICT_SUBSET" if not extra else "STRICT_SUPERSET" if not missing else "MIXED"}

def main():
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==reg.AFTER and set(c._load_deferred()["active"])==reg.AFTER,"Registry/ledger scope changed")
        output=(c.ROOT/"output").resolve()
        spec=api.build_family_spec(F);base=spec.baseline_seed
        args=Namespace(family=F,baseline_seed=base,solver="masters")
        _,_,union,env,source,union_targets,copy,candidate,targets,mode=cc._resolve(args)
        candidate=set(candidate)
        u=v.load(union)
        v.require(u["family"]==F and u["audit_pass"] is True and u["candidate_master_count"]==len(candidate) and set(u["candidate_masters"])==candidate,"Union identity")
        manifest=cc._manifest_path(F,"masters",base,env)
        m=v.load(manifest)
        v.require(m["family"]==F and m["baseline_seed"]==base.tag and m["candidate_envelope"]==env.tag and m["solver"]=="masters" and
                  Path(m["union_reduction_audit"]).resolve()==union.resolve() and Path(m["candidate_master_file"]).resolve()==copy.resolve() and
                  set(m["candidate_masters"])==candidate and m["closure_targets"]==targets and m.get("closure_mode")==mode,"Manifest mismatch")
        audit=c.AUDIT_DIR/(cc._stem(F,"masters",base,env)+"_audit.json")
        a=v.load(audit)
        v.require(a["family"]==F and a["baseline_seed"]==base.tag and a["candidate_envelope"]==env.tag and
                  a["candidate_master_count"]==len(candidate) and a["closure_target_count"]==len(targets),"Audit identity")
        evidence={}
        def pin(p):
            p=r.plain(p,output);evidence[str(p)]=v.digest(p);return p
        for p in (union,source,copy,manifest,audit):pin(p)
        rows=[];sets=[]
        seeds=env.one_axis_extensions()
        v.require(len(a["boundary_rows"])==3 and {x["seed"] for x in a["boundary_rows"]}=={s.tag for s in seeds},"Boundary scope")
        for seed in seeds:
            p=r.plain(cc._project(F,"masters",base,seed),output)
            v.require(not (p/"standard_guard_running.lock").exists(),"Active guard lock")
            for f in ("jobs.yaml","config/integralfamilies.yaml","config/kinematics.yaml",cc.MANDATORY_NAME):pin(p/f)
            v.require(cc._read_integrals(p/cc.MANDATORY_NAME,F)==targets,"Mandatory scope mismatch")
            receipt=p/"standard_guard_exit.json"
            saved=next(x for x in a["boundary_rows"] if x["seed"]==seed.tag)
            v.require(Path(saved["project"]).resolve()==p,"Audit project mismatch")
            row={"seed":seed.tag,"project":str(p),"state":"UNVERIFIED_COMPLETION"}
            if receipt.exists():
                pin(receipt);row["receipt"]=v.load(receipt)
            if r.completed(p):
                path,masters,source_mode=api.find_or_infer_masters(p,F,mandatory_targets=targets)
                pin(path);actual=set(masters);diff=classify(candidate,actual)
                row.update(state="COMPLETED",master_source=str(path),master_source_mode=source_mode,**diff)
                row["saved_audit_matches"]=(saved.get("master_count")==len(actual) and set(saved.get("missing_candidate_masters",[]))==candidate-actual and set(saved.get("new_masters",[]))==actual-candidate and Path(saved["masters_final"]).resolve()==path.resolve())
                sets.append(actual)
            rows.append(row)
            print("Q30_BOUNDARY",json.dumps({k:v for k,v in row.items() if k!="receipt"}),flush=True)
        decision="COMPLETION_OR_AUDIT_REVIEW"
        if len(sets)==3 and all(x.get("saved_audit_matches") for x in rows):
            if all(x==candidate for x in sets):decision="STABLE_REVIEW"
            elif all(x<=candidate for x in sets):decision="STRICT_SUBSET_REFINEMENT_REVIEW"
            else:decision="EXTRA_MASTER_UNION_OR_SCOPE_REVIEW"
        data={"schema_version":1,"status":"READ_ONLY_NOT_PROMOTION","family":F,"baseline":base.tag,"envelope":env.tag,"closure_mode":mode,
              "candidate_count":len(candidate),"union_target_count":len(union_targets),"closure_target_count":len(targets),
              "candidate_masters":sorted(candidate),"boundaries":rows,"decision":decision,
              "boundary_union":sorted(set.union(*sets)) if len(sets)==3 else None,
              "boundary_intersection":sorted(set.intersection(*sets)) if len(sets)==3 else None,
              "evidence":evidence,"ledger_sha256":v.digest(c.DEFERRED_PATH),"free_bytes":shutil.disk_usage(output).free}
        r.check_pins(evidence)
        report=c.AUDIT_DIR/f"three_loop_q30_stage5_diagnostic_{time.time_ns()}.json"
        with report.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2)
        print("Q30_DIAGNOSTIC",decision,"candidate",len(candidate),"targets",len(targets),flush=True)
        print("Q30_DIAGNOSTIC_REPORT",report,flush=True)
if __name__=="__main__":main()
