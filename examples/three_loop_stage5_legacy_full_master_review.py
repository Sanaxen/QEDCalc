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
from examples import three_loop_stage5_inventory_full_master_plan as inventory

NAME="three_loop_stage5_legacy_evidence_review_1798608209356247500.json"
SHA="3d9aaa00199099740b565ca083a54b56d1c9b668cb56ab12cfb24b2d91f10901"
Q02_NAME="three_loop_stage5_legacy_residual_q02_1798608283989840400.json"
Q02_SHA="8bb7e122d25f6375c895905186ca0f229431ec62ad2f386a747838d0d7ef0fb4"
Q05_NAME="three_loop_stage5_legacy_full_master_q05_1798609291877413800.json"
Q05_SHA="aa94a4bc3e4fa4f0bded359fb142bee486a4d954c3f221e5d4b8002e4bfe42c9"
Q05_EXP_NAME="three_loop_stage5_legacy_full_master_q05_expanded_1798609845471676800.json"
Q05_EXP_SHA="d9da4dab5c48c23fd3f04af329654a51d3fce3bfd0b17f6a00330df37b943298"
Q07_NAME="three_loop_stage5_legacy_full_master_q07_1798614485704705600.json"
Q07_SHA="bba30d562a237756d5449fe748d09c0689f8d95284c30309fae2bcdcd68b96ad"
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

def expand_q05_plan(p, prior):
    d=prior["detail"];a=d["audit"]
    base=set(p["preferred"]);old=set(p["residual"]);front=set(a["unresolved"])
    require(prior["status"]=="FULL_MASTER_CANDIDATE_REVIEW_REQUIRED"
            and prior["family"]=="Q05_full" and prior["plan"]==p
            and not prior["registry_mutated"] and not prior["actual_reduction_proven"]
            and d["guard"]["success"] and d["exact_set_match"]
            and not d["log_reported_noncanonical"] and not a["cycles"]
            and not a["missing_requested_rules"] and set(a["rules"])==old
            and len(old)==47 and len(base)==31 and len(front)==57
            and not front&set(p["mandatory"]),"Q05 prior frontier identity")
    rhs=set().union(*(set(v["terms"]) for v in a["rules"].values()))
    require(rhs-base==front and sum(set(v["terms"])<=base for v in a["rules"].values())==34,
            "Q05 direct closure identity")
    require(all((sum(max(i,0) for i in idx)<=8 and sum(max(-i,0) for i in idx)<=3
                 and sum(max(i-1,0) for i in idx)<=3)
                for k in base|old|front for _,idx in [api.parse_integral(k)]),"Expanded seed bounds")
    return {**p,"seed":"r8s3d3","mandatory":sorted(base|old|front),
            "residual":sorted(old|front),"source_report_sha256":Q05_SHA,
            "frontier_source_count":57,"original_nonmaster_count":47}

def verify_q05_composition(prior_a,new_a,base):
    """Compare all original exact rules after recursively closing their RHS."""
    import sympy as sp
    new=new_a["rules"];memo={};active=set()
    def expand(k):
        if k in base:return {k:sp.Integer(1)}
        if k in memo:return memo[k]
        require(k in new and k not in active,"Expanded rule not closed: "+k)
        active.add(k)
        out=combine(new[k]["terms"])
        active.remove(k);memo[k]=out
        return out
    def combine(terms):
        out={}
        for k,v in terms.items():
            c=sp.sympify(v)
            for t,w in expand(k).items():
                out[t]=out.get(t,sp.Integer(0))+c*w
        return {k:c for k,v in out.items() if (c:=sp.cancel(v))!=0}
    matches=[]
    for k,row in sorted(prior_a["rules"].items()):
        x=combine(row["terms"]);y=expand(k)
        require(all(sp.cancel(x.get(t,0)-y.get(t,0))==0 for t in x.keys()|y.keys()),
                "Q05 composition mismatch: "+k)
        matches.append(k)
    return matches

def composite_q05(old_a,new_a,base):
    """Use the old original rules and new frontier rules, not alternate unresolved routes."""
    from functools import lru_cache
    from sympy import QQ, sympify
    from sympy.polys.fields import field
    F,_,_=field("d,z",QQ)
    old=old_a["rules"];new=new_a["rules"];front=set(old_a["unresolved"])
    require(not (set(old)&front or (set(old)|front)&base)
            and set(new)==set(old)|front
            and not old_a["cycles"] and not new_a["cycles"]
            and not old_a["missing_requested_rules"] and not new_a["missing_requested_rules"],
            "Composite rule scope")
    require(set().union(*(set(r["terms"]) for r in old.values()))-base==front,
            "Old frontier identity")
    require(all(set(new[k]["terms"])<=base for k in front),"Frontier not directly closed")
    @lru_cache(None)
    def conv(v):return F.from_expr(sympify(v))
    rules={k:{t:str(conv(c).as_expr()) for t,c in sorted(new[k]["terms"].items())}
           for k in sorted(front)}
    matches=[];alternate=[]
    for k,r in sorted(old.items()):
        out={}
        for t,v in r["terms"].items():
            sub={t:"1"} if t in base else new[t]["terms"]
            for u,w in sub.items():
                out[u]=out.get(u,F.zero)+conv(v)*conv(w)
        out={u:c for u,c in out.items() if c}
        require(set(out)<=base,"Composite terminal closure")
        if set(new[k]["terms"])<=base:
            y=new[k]["terms"]
            require(all(out.get(t,F.zero)==conv(y.get(t,"0")) for t in out.keys()|y.keys()),
                    "Composite coefficient mismatch: "+k)
            matches.append(k)
        else:alternate.append(k)
        rules[k]={u:str(c.as_expr()) for u,c in sorted(out.items())}
    return {"rules":rules,"original_closed":len(old),"frontier_closed":len(front),
            "direct_cross_matches":matches,"unused_alternate_rules":alternate,
            "unused_alternate_frontier":new_a["unresolved"],"terminal_basis_count":len(base)}


def q07_firefly_plan(p,prior):
    d=prior["detail"];a=d["audit"];base=set(p["preferred"]);old=set(p["residual"]);front=set(a["unresolved"])
    require(prior["family"]=="Q07_full" and prior["status"]=="FULL_MASTER_CANDIDATE_REVIEW_REQUIRED"
            and prior["plan"]==p and not prior["registry_mutated"] and not prior["actual_reduction_proven"]
            and d["guard"]["success"] and d["exact_set_match"] and not d["log_reported_noncanonical"]
            and not a["cycles"] and not a["missing_requested_rules"] and set(a["rules"])==old
            and len(base)==30 and len(old)==41 and len(front)==1102 and not front&set(p["mandatory"]),
            "Q07 prior evidence scope")
    require(set().union(*(set(v["terms"]) for v in a["rules"].values()))-base==front
            and sum(set(v["terms"])<=base for v in a["rules"].values())==10,"Q07 prior RHS identity")
    return {**p,"solver":"firefly","source_report_sha256":Q07_SHA,"ordinary_direct_crosscheck_count":10}

def run(args):
    from examples import three_loop_master_basis_batch_controller as c
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    from three_loop.master_basis_batch import atomic_json
    e=Evidence(c.ROOT)
    is_inventory=args.family in inventory.SETTINGS
    name,h=(inventory.NAME,inventory.SHA) if is_inventory else (NAME,SHA)
    source=e.pin(e.audit/name);require(sha(source)==h,"Historical report pin")
    c._cache_registry_once()
    schedule=build_master_basis_schedule(load_topologies())
    require(schedule["audit_pass"] and schedule["master_basis_complete_family_count"]==45
            and schedule["complete_diagram_coverage"]==72 and not schedule["open_mathematical_reviews"]
            and not c._load_deferred()["active"],"Registry scope")
    spec=api.build_family_spec(args.family+"_full")
    p=(inventory.load_plan if is_inventory else load_plan)(e,args.family,read(source),spec)
    no_wsl_solver_or_guard()
    prior_q05=None;prior_q07=None
    if args.q09_firefly:
        require(args.family=="Q09","Direct FireFly review scoped to Q09")
        p={**p,"solver":"firefly"}
    if args.q07_firefly:
        require(args.family=="Q07","FireFly follow-up scoped to Q07")
        f=e.pin(e.audit/Q07_NAME);require(sha(f)==Q07_SHA,"Q07 prior report pin")
        prior_q07=read(f)
        oldproj=e.output/"kira_q07_full_stage5_full_master_candidate_r8s4d2"
        require(Path(prior_q07["project"]).resolve()==oldproj.resolve(),"Q07 prior project")
        st,old_detail=residual.state(e,oldproj,p,spec)
        require(st=="REVIEW_REQUIRED" and old_detail==prior_q07["detail"],"Q07 actual prior audit changed")
        for f,h in prior_q07["evidence_sha256"].items():require(sha(e.pin(f))==h,"Q07 source changed: "+f)
        for f in (*residual.INPUTS,residual.RECEIPT,residual.LOG,"standard_guard_exit.json"):e.pin(oldproj/f)
        for f in ("master_source","form_source"):e.pin(old_detail[f])
        p=q07_firefly_plan(p,prior_q07)
    if args.q05_expanded or args.q05_composite:
        require(args.family=="Q05","Expanded frontier is scoped to Q05")
        f=e.pin(e.audit/Q05_NAME);require(sha(f)==Q05_SHA,"Q05 prior report pin")
        prior_q05=read(f)
        oldproj=e.output/"kira_q05_full_stage5_full_master_candidate_r8s3d2"
        require(Path(prior_q05["project"]).resolve()==oldproj.resolve(),"Q05 prior project")
        st,old_detail=residual.state(e,oldproj,p,spec)
        require(st=="REVIEW_REQUIRED" and old_detail==prior_q05["detail"],"Q05 actual prior audit changed")
        for f,h in prior_q05["evidence_sha256"].items():require(sha(e.pin(f))==h,"Q05 evidence changed: "+f)
        for f in (*residual.INPUTS,residual.RECEIPT,residual.LOG,"standard_guard_exit.json"):
            e.pin(oldproj/f)
        for f in ("master_source","form_source"):e.pin(old_detail[f])
        p=expand_q05_plan(p,prior_q05)
    if args.q05_composite:
        f=e.pin(e.audit/Q05_EXP_NAME);require(sha(f)==Q05_EXP_SHA,"Q05 expanded report pin")
        expanded=read(f)
        proj=e.output/"kira_q05_full_stage5_full_master_candidate_expanded_r8s3d3"
        require(expanded["plan"]==p and expanded["family"]=="Q05_full"
                and expanded["status"]=="FULL_MASTER_CANDIDATE_REVIEW_REQUIRED"
                and not expanded["registry_mutated"] and Path(expanded["project"]).resolve()==proj.resolve(),
                "Q05 expanded project identity")
        st,detail=residual.state(e,proj,p,spec)
        require(st=="REVIEW_REQUIRED" and detail==expanded["detail"] and detail["exact_set_match"]
                and detail["guard"]["success"] and not detail["log_reported_noncanonical"],
                "Q05 actual expanded audit changed")
        for f,h in expanded["evidence_sha256"].items():require(sha(e.pin(f))==h,"Expanded evidence changed: "+f)
        for f in (*residual.INPUTS,residual.RECEIPT,residual.LOG,"standard_guard_exit.json"):e.pin(proj/f)
        for f in ("master_source","form_source"):e.pin(detail[f])
        proof=composite_q05(prior_q05["detail"]["audit"],detail["audit"],set(p["preferred"]))
        require(proof["original_closed"]==47 and proof["frontier_closed"]==57
                and len(proof["direct_cross_matches"])==41 and len(proof["unused_alternate_rules"])==6
                and set(proof["rules"])==set(p["residual"]),"Composite proof scope")
        e.unchanged()
        report=e.audit/f"three_loop_stage5_legacy_full_master_q05_composite_{time.time_ns()}.json"
        atomic_json(report,{"status":"FULL_MASTER_CANDIDATE_COMPOSITE_VERIFIED","family":"Q05_full",
            "plan":p,"detail":proof,"source_reports":[Q05_SHA,Q05_EXP_SHA],"evidence_sha256":e.pins,
            "actual_reduction_proven":True,"registry_mutated":False,"global_independence_proven":False,
            "independent_ibp_replay":False,"solver_executed":False})
        print("FULL_MASTER_CANDIDATE_REPORT",str(report),flush=True)
        print("FULL_MASTER_CANDIDATE_COMPOSITE_VERIFIED 47/47 original; 57/57 frontier; 41/41 direct cross-check; 31 terminal",flush=True)
        return 0
    print("FULL_MASTER_CANDIDATE_PLAN",json.dumps({k:len(v) if k in ("preferred","residual","mandatory","historical_registered_masters") else v
          for k,v in p.items() if k!="historical_boundaries"}),flush=True)
    report=e.audit/f"three_loop_stage5_legacy_full_master_{args.family.lower()}_{'expanded_' if args.q05_expanded else 'firefly_' if (args.q07_firefly or args.q09_firefly or is_inventory) else ''}{time.time_ns()}.json"
    def save(st,detail,proj=None):
        if args.q07_firefly and st=="VERIFIED":
            try:
                base=set(p["preferred"])
                direct={k:v for k,v in prior_q07["detail"]["audit"]["rules"].items() if set(v["terms"])<=base}
                detail["ordinary_direct_cross_matches"]=verify_q05_composition({"rules":direct},detail["audit"],base)
                require(len(detail["ordinary_direct_cross_matches"])==10,"Q07 direct crosscheck scope")
            except (ValueError,OSError,TypeError,RecursionError) as exc:
                st="REVIEW_REQUIRED";detail["review_reason"]=str(exc)
        if args.q05_expanded and st=="VERIFIED":
            try:
                detail["original_exact_composition_matches"]=verify_q05_composition(
                    prior_q05["detail"]["audit"],detail["audit"],set(p["preferred"]))
            except (ValueError,OSError,TypeError,RecursionError) as exc:
                st="REVIEW_REQUIRED";detail["review_reason"]=str(exc)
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
        return st
    if args.family=="Q02":
        try:
            detail=audit_q02(e,p)
        except (ValueError,OSError,TypeError,RecursionError) as exc:
            save("REVIEW_REQUIRED",{"reason":str(exc)});return 2
        save("VERIFIED",detail);return 0
    proj=e.output/("kira_"+p["family"].lower()+"_stage5_full_master_candidate_"+("expanded_" if args.q05_expanded else "firefly_" if (args.q07_firefly or args.q09_firefly or is_inventory) else "")+p["seed"])
    st,detail=residual.state(e,proj,p,spec)
    if st=="NEW":
        require(shutil.disk_usage(c.ROOT).free>=50_000_000_000,"SSD reserve")
        proj.mkdir(exist_ok=False)
        seed=api.Seed(*(int(x) for x in re.fullmatch(r"r(\d+)s(\d+)d(\d+)",p["seed"]).groups()))
        api.export_kira_project(spec,proj,seed=seed,solver=p["solver"],mandatory_file="mandatory.txt",
            preferred_masters_file="preferred.txt",reduce_sectors=p["reduce_sectors"],clean=False)
        for f in ("config/integralfamilies.yaml","config/kinematics.yaml"):
            shutil.copyfile(e.pin(e.output/p["config_source"]/f),proj/f)
        (proj/"jobs.yaml").write_text(residual.jobs(spec,p),encoding="utf-8",newline="\n")
        for f,k in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
            (proj/f).write_text("\n".join(p[k])+"\n",encoding="utf-8",newline="\n")
        atomic_json(proj/residual.RECEIPT,{"plan":p,"prior_sha256":p["source_report_sha256"],"inputs":{f:sha(proj/f) for f in residual.INPUTS}})
        st,detail=residual.state(e,proj,p,spec)
    st=save(st,detail,proj)
    if st=="PREPARED" and not args.prepare_only:
        no_wsl_solver_or_guard()
        rc=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
            "--project",str(proj.resolve()),"--log",residual.LOG,"--seconds",str(args.seconds)],cwd=c.ROOT).returncode
        st,detail=residual.state(e,proj,p,spec)
        require(st in ("STOPPED","VERIFIED","REVIEW_REQUIRED") and (rc==0)==(st!="STOPPED"),"Guard return mismatch")
        st=save(st,detail,proj)
    return 0 if st in ("PREPARED","VERIFIED") else 2

def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    p=argparse.ArgumentParser()
    p.add_argument("family",choices=sorted(set(SETTINGS)|set(inventory.SETTINGS)))
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--q05-expanded",action="store_true")
    mode.add_argument("--q05-composite",action="store_true")
    mode.add_argument("--q07-firefly",action="store_true")
    mode.add_argument("--q09-firefly",action="store_true")
    p.add_argument("--prepare-only",action="store_true")
    p.add_argument("--seconds",type=int,default=7200)
    args=p.parse_args()
    require(10<=args.seconds<=43200,"Time ceiling")
    with _controller_lock():return run(args)

if __name__=="__main__":
    raise SystemExit(main())
