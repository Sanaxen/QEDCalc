"""Guarded finite residual-union reduction, not registry promotion or global proof."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from examples.three_loop_stage5_legacy_evidence_review import (
    Evidence, completed_log, compare, key, require, sha, read, closure, master_file_inventory, reported_masters)
from three_loop import master_basis_api as api
from three_loop.kira_form_parser import iter_kira_form_rules

NAME="three_loop_stage5_legacy_evidence_review_1798606576542290300.json"
SHA="044bab2cb35ec630caafe2a312e4fa1e418433f1ae40a5e695f97287dfa9ab39"
PILOT_NAME="three_loop_stage5_legacy_residual_q02_1798607543619752000.json"
PILOT_SHA="56e724863e33b43aaf5d964a1da3befe0fe070bbd3c54a00b855699c60e66ae3"
Q01_NAME="three_loop_stage5_legacy_residual_q01_1798618045372716400.json"
Q01_SHA="fa4326a1b5e882b8fc122da8810c34caa115edaaac3f27cf941502c29e05bc1b"
INPUTS=("jobs.yaml","config/integralfamilies.yaml","config/kinematics.yaml",
        "mandatory.txt","preferred.txt","qedcalc_master_basis_manifest.json")
RECEIPT="legacy_residual_input_receipt.json"
LOG="legacy_residual_union.log"
SETTINGS={"Q01":(60,78,api.Seed(9,3,1),"kira_q01_full_demand_r9s3d0"),
          "Q02":(17,14,api.Seed(7,3,1),"kira_q02_full_firefly_master_union")}

def plan(record, short):
    n,count,seed,source=SETTINGS[short]
    family=short+"_full"
    require(record["status"]=="READ_ONLY_LEGACY_EVIDENCE_REVIEW"
            and record["matched"]==2 and record["required"]==7
            and record["registry_mutated"] is False and record["solver_executed"] is False,
            "Prior report identity")
    row=next(r for r in record["families"] if r["family"]==family)
    base=set(row["baseline_masters"])
    require(len(base)==n==row["baseline_count"] and row["basis_id"]==short+"_final"+str(n)
            and row["status"]=="REVIEW_REQUIRED" and len(row["axes"])==3,"Prior basis scope")
    axes={r["seed"]:r for r in row["axes"]}
    required={"Q01":{"r10s3d0","r9s4d0","r9s3d1"},"Q02":{"r10s4d2","r9s5d2","r9s4d3"}}[short]
    require(set(axes)==required,"Prior boundary scope")
    extra=set()
    for a in axes.values():
        q=a["target_closure"]
        require(not a.get("error") and not a["missing"] and not q["cycles"]
                and a["historical_audit_pass"] and a["historical_execution_pass"]
                and a["mandatory_target_count_matches"] and a["basis_in_targets"] and a["config_matches_baseline"],
                "Prior boundary identity")
        unresolved=set(q["unresolved"])
        if short=="Q01":
            require(q["required"]==971 and q["master"]==60 and q["explicit_rules"]==911
                    and unresolved==set(a["extra"]) and not a["raw_extra_in_mandatory"]
                    and unresolved==set(a["raw_extra_outside_mandatory"]),"Q01 frontier identity")
        else:
            require(q["required"]==110 and q["master"]==17 and q["explicit_rules"]==79
                    and a["exact_set_match"] and len(unresolved)==14
                    and unresolved==set(a["log_reported_noncanonical"])==set(a["unresolved_also_log_master"]),
                    "Q02 frontier identity")
        extra |= unresolved
    require(len(extra)==count and not base&extra,"Residual cardinality")
    if short=="Q01":
        require(axes["r9s3d1"]["target_closure"]["structurally_closed"] is True
                and axes["r9s3d1"]["exact_set_match"] is True
                and len(axes["r10s3d0"]["extra"])==57 and len(axes["r9s4d0"]["extra"])==65,
                "Q01 D-boundary identity")
    mandatory=sorted(base|extra)
    sectors=set()
    for name in mandatory:
        f,idx=api.parse_integral(name)
        require(f==family and key(f,idx)==name,"Integral identity")
        r=sum(max(i,0) for i in idx);s=sum(max(-i,0) for i in idx);d=sum(max(i-1,0) for i in idx)
        require(r<=seed.r and s<=seed.s and d<=seed.d,"Target outside seed: "+name)
        sectors.add(sum(1<<i for i,x in enumerate(idx) if x>0))
    maximal=sorted(x for x in sectors if not any(x!=y and (x&y)==x for y in sectors))
    require(maximal and min(maximal)>0,"Invalid sector scope")
    return {"family":family,"basis_id":row["basis_id"],"seed":seed.tag,"solver":"ordinary",
            "preferred":sorted(base),"residual":sorted(extra),"mandatory":mandatory,
            "reduce_sectors":maximal,"config_source":source}

def full_context_plan(p,pilot,top_sector):
    require(p["family"]=="Q02_full" and pilot["plan"]==p
            and pilot["status"]=="LEGACY_RESIDUAL_REVIEW_REQUIRED"
            and pilot["actual_reduction_proven"] is False and pilot["registry_mutated"] is False,
            "Prior pilot identity")
    detail=pilot["detail"];g=detail["guard"];a=detail["audit"]
    require(g["success"] is True and g["kira_returncode"]==0 and g["reason"]=="kira_exit"
            and detail["count"]==31 and not detail["missing"]
            and set(detail["extra"])==set(p["residual"]) and not detail["exact_set_match"]
            and a["explicit_rules"]==0 and set(a["unresolved"])==set(p["residual"]) and not a["proven"],
            "Prior pilot result mismatch")
    require(top_sector>0 and all((x&top_sector)==x for x in p["reduce_sectors"]),"Full sector scope")
    return {**p,"seed":"r9s4d2","reduce_sectors":[top_sector],
            "context":"full_historical_envelope","pilot_sha256":PILOT_SHA}

def jobs(spec,p):
    seed=api.Seed(*(int(x) for x in re.fullmatch(r"r(\d+)s(\d+)d(\d+)",p["seed"]).groups()))
    return api.render_jobs_yaml(spec,seed,solver=p.get("solver","ordinary"),mandatory_file="mandatory.txt",
            preferred_masters_file="preferred.txt",reduce_sectors=p["reduce_sectors"])+(
            "  - kira2form:\n      target:\n        - ["+p["family"]+",mandatory.txt]\n")

def export_audit(path,p):
    # Kira's exact symbolic output is checked structurally and coefficients
    # parsed in QQ(d,z). No independent IBP generation/replay is claimed.
    from examples.three_loop_stage5_vp03_exact_union import exact_coeff
    import sympy as sp
    family=p["family"];base=set(p["preferred"]);targets=set(p["mandatory"])
    rules={};seen=set();proof={}
    for rule in iter_kira_form_rules(path,family=family):
        lhs=key(family,rule.lhs.indices)
        require(lhs in targets and lhs not in seen,"Unexpected/duplicate FORM rule: "+lhs)
        seen.add(lhs)
        require(rule.is_zero or rule.terms,"Invalid scalar RHS")
        terms={}
        for t in rule.terms:
            rhs=key(family,t.integral.indices)
            terms[rhs]=terms.get(rhs,sp.Integer(0))+exact_coeff(t.coefficient_form)
        terms={k:sp.cancel(v) for k,v in terms.items()}
        terms={k:v for k,v in terms.items() if v!=0}
        if lhs in base:
            require(terms=={lhs:sp.Integer(1)},"Master identity changed")
            continue
        rules[lhs]=set(terms)
        proof[lhs]={"rhs_form":rule.rhs_form,"terms":{k:str(v) for k,v in sorted(terms.items())}}
    result=closure(base,set(p["residual"]),rules)
    result["missing_requested_rules"]=sorted(set(p["residual"])-rules.keys())
    result["proven"]=result["structurally_closed"] and not result["missing_requested_rules"]
    if p.get("candidate_union"):
        result["master_identity_rules"]=sorted(seen&base)
    result["rules"]=proof
    return result

def state(e,project,p,spec):
    from examples.three_loop_stage5_vp05_s_local_candidate_check import ordinary_path
    if not project.exists():return "NEW",None
    ordinary_path(project)
    receipt=read(project/RECEIPT)
    require(receipt["plan"]==p and receipt["prior_sha256"]==p.get("source_report_sha256",SHA) and set(receipt["inputs"])==set(INPUTS),
            "Residual input receipt")
    for f,h in receipt["inputs"].items():
        ordinary_path(project/f)
        require(sha(project/f)==h,"Input changed: "+f)
    require((project/"jobs.yaml").read_text(encoding="utf-8")==jobs(spec,p),"Job identity")
    for f,k in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
        require((project/f).read_text(encoding="utf-8").splitlines()==p[k],"Target list changed")
    for f in ("config/integralfamilies.yaml","config/kinematics.yaml"):
        require(sha(project/f)==sha(e.output/p["config_source"]/f),"Source config mismatch")
    require(not (project/"standard_guard_running.lock").exists(),"Active guard")
    guard=project/"standard_guard_exit.json"
    if not guard.exists():
        require({x.relative_to(project).as_posix() for x in project.rglob("*") if x.is_file()}==set(INPUTS)|{RECEIPT},
                "Preserve interrupted project")
        return "PREPARED",None
    g=read(guard);out={"guard":g,"guard_sha256":sha(guard)}
    if not g.get("success"):return "STOPPED",out
    require(g.get("kira_returncode")==0 and g.get("reason")=="kira_exit" and g.get("mirror_failures")==0,"Guard completion")
    log_text=(project/LOG).read_text(encoding="utf-8",errors="replace")
    require(completed_log(log_text),"Log completion")
    out["log_sha256"]=sha(project/LOG)
    if p.get("context")=="full_historical_envelope" or p.get("candidate_union"):
        out["master_file_inventory"]=master_file_inventory(e,project,p["family"],set(p["preferred"]),set(p["mandatory"]))
        out["log_reported_noncanonical"]=sorted(reported_masters(log_text,p["family"])-set(p["preferred"]))
        out["log_master_count_markers"]=[int(x) for x in re.findall(r"Number of master integrals:\s*(\d+)",log_text)]
    try:
        if p.get("candidate_union"):
            path=project/"results"/p["family"]/"masters"
            raw=e.masters(path,p["family"])
            inventory=out["master_file_inventory"]
            require("masters" in inventory and not inventory.get("masters.final",{}).get("extra"),
                    "Unexpected final RHS master outside full candidate")
        else:
            path,raw=api.find_master_list(project,p["family"])
        out.update(compare(set(p["preferred"]),set(raw)),master_source=str(path),master_sha256=sha(path))
        forms=sorted((project/"results"/p["family"]).glob("kira_mandatory*.inc"))
        require(len(forms)==1,"Expected unique FORM export")
        out.update(form_source=str(forms[0]),form_sha256=sha(forms[0]))
        out["audit"]=export_audit(forms[0],p)
        require(out["exact_set_match"] and out["audit"]["proven"]
                and not out.get("log_reported_noncanonical"),"Residual closure required")
        if p.get("candidate_union"):
            require(reported_masters(log_text,p["family"])|set(out["audit"]["master_identity_rules"])==set(p["preferred"]),
                    "Requested full master evidence does not cover candidate")
    except (ValueError,OSError,TypeError,RecursionError) as exc:
        out["review_reason"]=str(exc)
        return "REVIEW_REQUIRED",out
    return "VERIFIED",out

def q01_firefly_plan(p,prior):
    d=prior["detail"];a=d["audit"];base=set(p["preferred"]);old=set(p["residual"]);front=set(a["unresolved"])
    require(prior["family"]=="Q01_full" and prior["status"]=="LEGACY_RESIDUAL_REVIEW_REQUIRED"
            and prior["plan"]==p and not prior["registry_mutated"] and not prior["actual_reduction_proven"]
            and d["guard"]["success"] and d["exact_set_match"] and not d["missing"] and not d["extra"]
            and not a["cycles"] and not a["missing_requested_rules"] and set(a["rules"])==old
            and len(base)==60 and len(old)==78 and len(front)==377 and not front&set(p["mandatory"]),
            "Q01 prior evidence scope")
    require(set().union(*(set(v["terms"]) for v in a["rules"].values()))-base==front
            and sum(set(v["terms"])<=base for v in a["rules"].values())==15,"Q01 prior RHS identity")
    return {**p,"solver":"firefly","candidate_union":True,"context":"restricted_residual_union",
            "source_report_sha256":Q01_SHA,"ordinary_direct_crosscheck_count":15}


def run(args):
    from examples import three_loop_master_basis_batch_controller as c
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    from three_loop.master_basis_batch import atomic_json
    e=Evidence(c.ROOT)
    source=e.pin(e.audit/NAME)
    require(sha(source)==SHA,"Prior report changed")
    record=read(source)
    p=plan(record,args.family)
    row=next(r for r in record["families"] if r["family"]==p["family"])
    for name,h in row["evidence_sha256"].items():
        require(sha(e.pin(name))==h,"Prior input evidence changed: "+name)
    c._cache_registry_once()
    schedule=build_master_basis_schedule(load_topologies())
    require(schedule["audit_pass"] and schedule["master_basis_complete_family_count"]==45
            and schedule["complete_diagram_coverage"]==72 and not schedule["open_mathematical_reviews"]
            and not c._load_deferred()["active"],"Registry scope")
    spec=api.build_family_spec(p["family"])
    require(spec.master_basis_id==p["basis_id"] and len(spec.propagators)==12
            and all((x&spec.top_sector)==x for x in p["reduce_sectors"]),"Canonical family identity")
    no_wsl_solver_or_guard()
    inventory={};prior_q01=None
    if args.q01_firefly:
        require(args.family=="Q01","FireFly follow-up is scoped to Q01")
        pp=e.pin(e.audit/Q01_NAME);require(sha(pp)==Q01_SHA,"Q01 prior report changed")
        prior_q01=read(pp)
        old_project=e.output/"kira_q01_full_stage5_legacy_residual_r9s3d1"
        require(Path(prior_q01["project"]).resolve()==old_project.resolve(),"Prior Q01 project")
        prior_state,prior_detail=state(e,old_project,p,spec)
        require(prior_state=="REVIEW_REQUIRED" and prior_detail==prior_q01["detail"]
                and sha(e.pin(old_project/RECEIPT))==prior_q01["input_receipt_sha256"],"Q01 actual prior result changed")
        for f,h in prior_q01["evidence_sha256"].items():require(sha(e.pin(f))==h,"Q01 source changed: "+f)
        for f in (*INPUTS,LOG,"standard_guard_exit.json"):e.pin(old_project/f)
        for k in ("master_source","form_source"):e.pin(prior_detail[k])
        log=e.pin(old_project/LOG).read_text(encoding="utf-8",errors="replace")
        require(reported_masters(log,p["family"])==set(p["preferred"]),"Q01 prior selected master identity")
        p=q01_firefly_plan(p,prior_q01)
    if args.full_context:
        require(args.family=="Q02","Full-context follow-up is scoped to Q02")
        pp=e.pin(e.audit/PILOT_NAME)
        require(sha(pp)==PILOT_SHA,"Pilot report changed")
        pilot=read(pp)
        old_project=e.output/"kira_q02_full_stage5_legacy_residual_r7s3d1"
        require(Path(pilot["project"]).resolve()==old_project.resolve(),"Prior pilot project")
        prior_state,prior_detail=state(e,old_project,p,spec)
        require(prior_state=="REVIEW_REQUIRED" and prior_detail==pilot["detail"]
                and sha(e.pin(old_project/RECEIPT))==pilot["input_receipt_sha256"],"Pilot actual result changed")
        for f in (*INPUTS,LOG,"standard_guard_exit.json"):
            e.pin(old_project/f)
        for k in ("master_source","form_source"):e.pin(prior_detail[k])
        p=full_context_plan(p,pilot,spec.top_sector)
        for name in ("kira_q02_full_firefly_master_union","kira_q02_full_firefly_final17_r10s4d2",
                     "kira_q02_full_firefly_final17_r9s5d2","kira_q02_full_firefly_final17_r9s4d3"):
            inventory[name]=master_file_inventory(e,e.output/name,p["family"],set(p["preferred"]),set(p["mandatory"]))
        print("LEGACY_HISTORICAL_MASTER_INVENTORY",json.dumps(inventory),flush=True)
    proj=e.output/("kira_"+p["family"].lower()+"_stage5_legacy_residual_"+
        ("full_" if args.full_context else "firefly_" if args.q01_firefly else "")+p["seed"])
    st,detail=state(e,proj,p,spec)
    print("LEGACY_RESIDUAL_PLAN",json.dumps({k:(len(v) if k in ("preferred","mandatory","residual") else v) for k,v in p.items()}),flush=True)
    if st=="NEW":
        require(shutil.disk_usage(c.ROOT).free>=50_000_000_000,"SSD reserve")
        proj.mkdir(exist_ok=False)
        seed=api.Seed(*(int(x) for x in re.fullmatch(r"r(\d+)s(\d+)d(\d+)",p["seed"]).groups()))
        api.export_kira_project(spec,proj,seed=seed,solver=p["solver"],mandatory_file="mandatory.txt",
            preferred_masters_file="preferred.txt",reduce_sectors=p["reduce_sectors"],clean=False)
        # Use the exact historical propagator/kinematics order, not an inferred
        # or newly normalized basis convention.
        for f in ("config/integralfamilies.yaml","config/kinematics.yaml"):
            shutil.copyfile(e.pin(e.output/p["config_source"]/f),proj/f)
        (proj/"jobs.yaml").write_text(jobs(spec,p),encoding="utf-8",newline="\n")
        for f,k in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
            (proj/f).write_text("\n".join(p[k])+"\n",encoding="utf-8",newline="\n")
        atomic_json(proj/RECEIPT,{"plan":p,"prior_sha256":p.get("source_report_sha256",SHA),"inputs":{f:sha(proj/f) for f in INPUTS}})
        st,detail=state(e,proj,p,spec)
    report=e.audit/f"three_loop_stage5_legacy_residual_{args.family.lower()}_{'firefly_' if args.q01_firefly else ''}{time.time_ns()}.json"
    def save():
        nonlocal st
        if args.q01_firefly and st=="VERIFIED":
            from examples.three_loop_stage5_legacy_full_master_review import verify_q05_composition
            base=set(p["preferred"])
            direct={k:v for k,v in prior_q01["detail"]["audit"]["rules"].items() if set(v["terms"])<=base}
            try:
                detail["ordinary_direct_cross_matches"]=verify_q05_composition({"rules":direct},detail["audit"],base)
                require(len(detail["ordinary_direct_cross_matches"])==15,"Q01 direct crosscheck scope")
            except (ValueError,OSError,TypeError,RecursionError) as exc:
                st="REVIEW_REQUIRED";detail["review_reason"]=str(exc)
        e.unchanged()
        atomic_json(report,{"status":"LEGACY_RESIDUAL_"+st,"family":p["family"],"plan":p,"project":str(proj),
            "detail":detail,"historical_master_inventory":inventory,"evidence_sha256":e.pins,"input_receipt_sha256":sha(proj/RECEIPT),
            "actual_reduction_proven":st=="VERIFIED","registry_mutated":False,
            "global_independence_proven":False,"independent_ibp_replay":False})
        brief={k:v for k,v in (detail or {}).items() if k!="audit"}
        if detail and "audit" in detail:brief["audit"]={k:v for k,v in detail["audit"].items() if k!="rules"}
        print("LEGACY_RESIDUAL_REPORT",str(report),flush=True)
        print("LEGACY_RESIDUAL_"+st,json.dumps(brief),flush=True)
    save()
    if st=="PREPARED" and not args.prepare_only:
        no_wsl_solver_or_guard()
        rc=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
            "--project",str(proj.resolve()),"--log",LOG,"--seconds",str(args.seconds)],cwd=c.ROOT).returncode
        st,detail=state(e,proj,p,spec)
        require(st in ("STOPPED","VERIFIED","REVIEW_REQUIRED") and (rc==0)==(st!="STOPPED"),"Guard return mismatch")
        save()
    return 0 if st in ("PREPARED","VERIFIED") else 2

def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    p=argparse.ArgumentParser()
    p.add_argument("family",choices=SETTINGS)
    p.add_argument("--prepare-only",action="store_true")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--full-context",action="store_true")
    mode.add_argument("--q01-firefly",action="store_true")
    p.add_argument("--seconds",type=int,default=7200)
    args=p.parse_args()
    require(10<=args.seconds<=43200,"Time ceiling")
    with _controller_lock():return run(args)

if __name__=="__main__":
    raise SystemExit(main())
