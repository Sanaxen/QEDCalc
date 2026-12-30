"""Audit complete master lists, distinguishing selected masters from RHS-only lists.

No automatic registration; read-only Q02 existing FORM validation, guarded fresh
exact union exports for Q05/Q07/Q09 only if explicitly invoked.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from examples import three_loop_stage5_legacy_residual_union as residual
from examples.three_loop_stage5_legacy_evidence_review import (
    Evidence, require, sha, read, reported_masters, completed_log)
from three_loop import master_basis_api as api

NAME="three_loop_stage5_legacy_evidence_review_1798608209356247500.json"
SHA="3d9aaa00199099740b565ca083a54b56d1c9b668cb56ab12cfb24b2d91f10901"
Q02_NAME="three_loop_stage5_legacy_residual_q02_1798608283989840400.json"
Q02_SHA="8bb7e122d25f6375c895905186ca0f229431ec62ad2f386a747838d0d7ef0fb4"
SETTINGS={"Q02":(17,31,110,"r9s4d2","kira_q02_full_firefly_master_union"),
          "Q05":(13,31,78,"r8s3d2","kira_q05_full_firefly_union_r8s3d0"),
          "Q07":(25,30,71,"r8s4d2","kira_q07_full_firefly_union_r8s3d0"),
          "Q09":(17,32,53,"r8s3d2","kira_q09_full_firefly_union_r8s3d0")}

def candidate_sets(row,short):
    old,n,_,_,_=SETTINGS[short]
    base=set(row["baseline_masters"])
    require(row["family"]==short+"_full" and row["basis_id"]==short+"_final"+str(old)
            and len(base)==old and row["status"]=="REVIEW_REQUIRED" and len(row["axes"])==3,"Historical row identity")
    sets=[]
    for a in row["axes"]:
        inv=a["master_file_inventory"]
        require(not a.get("error") and a["config_matches_baseline"] and a["exact_set_match"]
                and inv["masters.final"]["exact_set_match"] and inv["masters"]["count"]==n
                and not inv["masters"]["missing"] and len(inv["masters"]["extra"])==n-old
                and set(inv["masters"]["extra"])==set(inv["masters"]["noncanonical_selected"]),
                "Historical full/final master list scope")
        if short!="Q02":
            require(a["completion_marker_only"] and a["operational_mandatory_selection_evidence"],"Historical completion")
        sets.append(base|set(inv["masters"]["extra"]))
    require(len(sets[0])==n and all(x==sets[0] for x in sets),"Full master sets disagree")
    return base,sets[0]

def boundary_project(e,short,seed):
    if short=="Q02":return e.output/("kira_q02_full_firefly_final17_"+seed)
    return e.output/("kira_"+short.lower()+"_full_firefly_candidate_closure_r8s3d0_"+seed)

def load_plan(e,short,record,spec):
    require(record["status"]=="READ_ONLY_LEGACY_EVIDENCE_REVIEW" and record["matched"]==2
            and not record["registry_mutated"] and not record["solver_executed"],"Historical report identity")
    row=next(r for r in record["families"] if r["family"]==short+"_full")
    old,base=candidate_sets(row,short)
    _,n,count,seed,source=SETTINGS[short]
    require(spec.master_basis_id==row["basis_id"] and spec.family_id==row["family"],"Registry identity changed")
    for name,h in row["evidence_sha256"].items():
        require(sha(e.pin(name))==h,"Historical evidence changed: "+name)
    plans=[];targetset=None
    for a in row["axes"]:
        proj=boundary_project(e,short,a["seed"])
        require(e.masters(proj/"results"/spec.family_id/"masters",spec.family_id)==base
                and e.masters(proj/"results"/spec.family_id/"masters.final",spec.family_id)==old,"Actual historical master list mismatch")
        target=proj/("q02_firefly_final17_boundary_targets" if short=="Q02" else "mandatory_candidate_closure_targets.txt")
        current=e.masters(target,spec.family_id)
        require(len(current)==count and base<=current,"Historical mandatory scope")
        require(targetset is None or current==targetset,"Historical mandatory sets disagree")
        targetset=current
        plans.append({"seed":a["seed"],"project":str(proj),"target":str(target)})
    if short=="Q02":
        prior=e.pin(e.audit/Q02_NAME);require(sha(prior)==Q02_SHA,"Q02 full pilot pin")
        result=read(prior);d=result["detail"]
        require(result["family"]==spec.family_id and result["status"]=="LEGACY_RESIDUAL_REVIEW_REQUIRED"
                and set(result["plan"]["mandatory"])==base and set(result["plan"]["preferred"])==old
                and d["count"]==n and not d["missing"] and set(d["extra"])==base-old
                and d["guard"]["success"] and d["audit"]["explicit_rules"]==0,
                "Full-context pilot result")
        for f,h in result["evidence_sha256"].items():require(sha(e.pin(f))==h,"Pilot source changed: "+f)
        for k in ("master","form","log","guard"):
            path=d.get(k+"_source")
            if not path:
                path=Path(result["project"])/({"log":residual.LOG,"guard":"standard_guard_exit.json"}[k])
            require(sha(e.pin(path))==d[k+"_sha256"],"Pilot output changed: "+k)
    return {"family":spec.family_id,"basis_id":row["basis_id"],"candidate_basis_id":short+"_final"+str(n),
            "seed":seed,"solver":"ordinary","preferred":sorted(base),"residual":sorted(targetset-base),
            "mandatory":sorted(targetset),"reduce_sectors":[spec.top_sector],"config_source":source,
            "candidate_union":True,"context":"full_historical_envelope","source_report_sha256":SHA,
            "historical_boundaries":plans,"historical_registered_masters":sorted(old)}

def compare_exports(a,b):
    import sympy as sp
    require(set(a["rules"])==set(b["rules"]),"Cross-seed rule scope")
    matches=[]
    # Actual historical FireFly exports are expected to be direct; reject
    # any hidden intermediate instead of comparing different rule graphs.
    for k in sorted(a["rules"]):
        x=a["rules"][k]["terms"];y=b["rules"][k]["terms"]
        require(all(sp.cancel(sp.sympify(x.get(t,"0"))-sp.sympify(y.get(t,"0")))==0 for t in set(x)|set(y)),
                "Cross-seed coefficient mismatch: "+k)
        matches.append(k)
    return matches

def audit_q02(e,p):
    base=set(p["preferred"]);rows=[];reference=None
    for entry in p["historical_boundaries"]:
        proj=Path(entry["project"])
        log=e.pin(proj/("q02_firefly_final17_"+entry["seed"]+".log"))
        text=log.read_text(encoding="utf-8",errors="replace")
        require(completed_log(text) and reported_masters(text,p["family"])==base,"Q02 requested masters/log")
        path=e.pin(proj/"results"/p["family"]/"kira_q02_firefly_final17_boundary_targets.inc")
        a=residual.export_audit(path,p)
        require(a["proven"] and all(set(x["terms"])<=base for x in a["rules"].values()),"Q02 direct terminal closure")
        matches=[] if reference is None else compare_exports(reference,a)
        if reference is None:reference=a
        rows.append({"seed":entry["seed"],"form_sha256":sha(path),"audit":a,"cross_seed_matches":matches})
    return rows

def run(args):
    from examples import three_loop_master_basis_batch_controller as c
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    from three_loop.master_basis_batch import atomic_json
    e=Evidence(c.ROOT)
    source=e.pin(e.audit/NAME);require(sha(source)==SHA,"Historical report pin")
    c._cache_registry_once()
    schedule=build_master_basis_schedule(load_topologies())
    require(schedule["audit_pass"] and schedule["master_basis_complete_family_count"]==45
            and schedule["complete_diagram_coverage"]==72 and not schedule["open_mathematical_reviews"]
            and not c._load_deferred()["active"],"Registry scope")
    spec=api.build_family_spec(args.family+"_full")
    p=load_plan(e,args.family,read(source),spec)
    no_wsl_solver_or_guard()
    print("FULL_MASTER_CANDIDATE_PLAN",json.dumps({k:len(v) if k in ("preferred","residual","mandatory","historical_registered_masters") else v
          for k,v in p.items() if k!="historical_boundaries"}),flush=True)
    report=e.audit/f"three_loop_stage5_legacy_full_master_{args.family.lower()}_{time.time_ns()}.json"
    def save(st,detail,proj=None):
        e.unchanged()
        atomic_json(report,{"status":"FULL_MASTER_CANDIDATE_"+st,"family":p["family"],"plan":p,"detail":detail,
            "project":str(proj) if proj else None,"evidence_sha256":e.pins,
            "actual_reduction_proven":st=="VERIFIED","registry_mutated":False,
            "global_independence_proven":False,"independent_ibp_replay":False})
        print("FULL_MASTER_CANDIDATE_REPORT",str(report),flush=True)
        if isinstance(detail,list):
            brief=[{"seed":r["seed"],"explicit_rules":r["audit"]["explicit_rules"],
                    "cross_seed_matches":len(r["cross_seed_matches"])} for r in detail]
        else:brief={k:v for k,v in (detail or {}).items() if k!="audit"}
        print("FULL_MASTER_CANDIDATE_"+st,json.dumps(brief),flush=True)
    if args.family=="Q02":
        try:
            detail=audit_q02(e,p)
        except (ValueError,OSError,TypeError,RecursionError) as exc:
            save("REVIEW_REQUIRED",{"reason":str(exc)});return 2
        save("VERIFIED",detail);return 0
    proj=e.output/("kira_"+p["family"].lower()+"_stage5_full_master_candidate_"+p["seed"])
    st,detail=residual.state(e,proj,p,spec)
    if st=="NEW":
        require(shutil.disk_usage(c.ROOT).free>=50_000_000_000,"SSD reserve")
        proj.mkdir(exist_ok=False)
        seed=api.Seed(*(int(x) for x in re.fullmatch(r"r(\d+)s(\d+)d(\d+)",p["seed"]).groups()))
        api.export_kira_project(spec,proj,seed=seed,solver="ordinary",mandatory_file="mandatory.txt",
            preferred_masters_file="preferred.txt",reduce_sectors=p["reduce_sectors"],clean=False)
        for f in ("config/integralfamilies.yaml","config/kinematics.yaml"):
            shutil.copyfile(e.pin(e.output/p["config_source"]/f),proj/f)
        (proj/"jobs.yaml").write_text(residual.jobs(spec,p),encoding="utf-8",newline="\n")
        for f,k in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
            (proj/f).write_text("\n".join(p[k])+"\n",encoding="utf-8",newline="\n")
        atomic_json(proj/residual.RECEIPT,{"plan":p,"prior_sha256":SHA,"inputs":{f:sha(proj/f) for f in residual.INPUTS}})
        st,detail=residual.state(e,proj,p,spec)
    save(st,detail,proj)
    if st=="PREPARED" and not args.prepare_only:
        no_wsl_solver_or_guard()
        rc=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
            "--project",str(proj.resolve()),"--log",residual.LOG,"--seconds",str(args.seconds)],cwd=c.ROOT).returncode
        st,detail=residual.state(e,proj,p,spec)
        require(st in ("STOPPED","VERIFIED","REVIEW_REQUIRED") and (rc==0)==(st!="STOPPED"),"Guard return mismatch")
        save(st,detail,proj)
    return 0 if st in ("PREPARED","VERIFIED") else 2

def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    p=argparse.ArgumentParser()
    p.add_argument("family",choices=SETTINGS)
    p.add_argument("--prepare-only",action="store_true")
    p.add_argument("--seconds",type=int,default=7200)
    args=p.parse_args()
    require(10<=args.seconds<=43200,"Time ceiling")
    with _controller_lock():return run(args)

if __name__=="__main__":
    raise SystemExit(main())
