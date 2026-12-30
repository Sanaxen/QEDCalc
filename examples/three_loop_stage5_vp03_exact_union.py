"""Guarded symbolic reduction and explicit FORM-rule coverage audit for VP03."""
from __future__ import annotations
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from examples import three_loop_stage5_vp03_joint_union as j
from three_loop.kira_form_parser import iter_kira_form_rules
from three_loop.kira_form_coefficients import form_coefficient_to_sympy
import sympy as sp

F = j.F
NAME = "three_loop_stage5_vp03_joint_union_1798602624070995400.json"
SHA = "5c164d587229af54aa4c9fccccdbfcc89da15fd87302a4adab0b0b11ca95a606"
MASTER_SHA = "7292d61ba73b442a4a81f7c3816acd0e743050faba9995338aa6854e0756de0f"
LOG_SHA = "3b0683b106c36e2451a2a0c655f64ee257bc71273372af93cfeb4c6a3f3c18e5"
GUARD_SHA = "ef6a7cd5ac5e962fba963216c844e831d5cfe40d5f2c860f8967ab779fa6a6f7"
INPUT_SHA = "9f0fddbdf7d7210c89b0e3e173ed7a03ea8b2c55f6e61e59772935a05744a418"
LOG = "vp03_exact_union.log"
RECEIPT = "vp03_exact_input_receipt.json"
INPUTS = j.INPUTS
require = j.require
digest = j.digest
read = j.read


def validate_joint(report, plan):
    d = report["detail"]
    g = d["guard"]
    require(report["status"] == j.STATUS and report["state"] == "COMPLETED"
            and report["plan"] == plan and report["actual_reduction_proven"] is False
            and report["global_independence_proven"] is False and report["registry_mutated"] is False,
            "Joint report scope")
    require(g["success"] is True and g["kira_returncode"] == 0 and g["reason"] == "kira_exit"
            and g["mirror_failures"] == 0 and d["actual_count"] == 17 and d["exact_set_match"] is True
            and not d["extra"] and not d["missing"] and sorted(d["actual_masters"]) == plan["preferred"],
            "Joint master or guard mismatch")
    require(d["master_sha256"] == MASTER_SHA and d["log_sha256"] == LOG_SHA
            and d["guard_sha256"] == GUARD_SHA and report["input_receipt_sha256"] == INPUT_SHA,
            "Joint proof pin mismatch")


def render_jobs(api, spec):
    return api.render_jobs_yaml(spec,api.Seed(8,4,1),solver="ordinary",
               mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt") + (
               "  - kira2form:\n      target:\n        - [VP03_full,mandatory.txt]\n")


def fmt(x):
    require(x.family == F and len(x.indices) == 12,"Integral identity")
    return F+"["+",".join(map(str,x.indices))+"]"


def exact_coeff(source):
    # Only integer arithmetic in the generic dimensionless d,z field.
    require(re.fullmatch(r"[0-9dznum e()+*/^\-\s]+",source) is not None
            and not re.search(r"\d\s+\d",source), "Unsupported exact coefficient syntax")
    x = form_coefficient_to_sympy(source)
    require(not x.has(sp.Float,sp.zoo,sp.oo,sp.nan,sp.I),"Non-rational coefficient")
    d,z=sp.symbols("d z")
    require(x.free_symbols <= {d,z},"Unexpected coefficient symbols")
    y=sp.cancel(x)
    n,b=y.as_numer_denom()
    require(not sp.Poly(b,d,z,domain=sp.QQ).is_zero,"Zero polynomial denominator")
    sp.Poly(n,d,z,domain=sp.QQ)
    return y


def audit_export(path, mandatory, preferred):
    master=set(preferred); targets=set(mandatory)-master
    require(len(master)==17 and len(targets)==20 and len(set(mandatory))==37,
            "Exact audit scope")
    checked={}; seen=set()
    for rule in iter_kira_form_rules(path,family=F):
        lhs=fmt(rule.lhs)
        require(lhs in set(mandatory) and lhs not in seen,"Unexpected or duplicate rule: "+lhs)
        seen.add(lhs)
        require(rule.terms or rule.is_zero,"Missing/nonzero scalar RHS: "+lhs)
        coefficients={}; raw=[]
        for term in rule.terms:
            rhs=fmt(term.integral)
            require(rhs in master,"Noncanonical RHS: "+rhs)
            value=exact_coeff(term.coefficient_form)
            coefficients[rhs]=coefficients.get(rhs,sp.Integer(0))+value
            raw.append({"master":rhs,"form":term.coefficient_form})
        coefficients={k:sp.cancel(v) for k,v in coefficients.items()}
        coefficients={k:v for k,v in coefficients.items() if v!=0}
        if lhs in master:
            require(coefficients=={lhs:sp.Integer(1)},"Master identity changed: "+lhs)
            continue
        require(rule.terms or rule.is_zero,"No explicit reduction")
        checked[lhs]={"terms":[{"master":k,"coefficient":str(v)} for k,v in sorted(coefficients.items())],
                      "form_terms":raw,"rhs_form":rule.rhs_form,"explicit_zero":rule.is_zero}
    missing=sorted(targets-set(checked))
    return {"covered":len(checked),"required":20,"missing":missing,"rules":checked,
            "master_identity_rules":len(seen&master),"all_extra_reduced":not missing}


def state(project,plan,api,spec):
    if not project.exists():return "NEW",None
    from examples.three_loop_stage5_vp05_s_local_candidate_check import ordinary_path
    ordinary_path(project)
    rec=read(project/RECEIPT)
    require(rec["plan"]==plan and rec["joint_sha256"]==SHA and set(rec["inputs"])==set(INPUTS),
            "Exact input receipt mismatch")
    for f,h in rec["inputs"].items():
        ordinary_path(project/f)
        require(digest(project/f)==h,"Changed exact input "+f)
    require((project/"jobs.yaml").read_text(encoding="utf-8")==render_jobs(api,spec),"Exact jobs mismatch")
    for f,key in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
        require((project/f).read_text(encoding="utf-8").splitlines()==plan[key],"Target list mismatch")
    require(not (project/"standard_guard_running.lock").exists(),"Active exact guard")
    guard=project/"standard_guard_exit.json"
    if not guard.exists():
        files={p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}
        require(files==set(INPUTS)|{RECEIPT},"Preserve incomplete project")
        return "PREPARED",None
    g=read(guard);detail={"guard":g,"guard_sha256":digest(guard)}
    if not g.get("success"):return "STOPPED",detail
    require(g.get("success") is True and g.get("kira_returncode")==0
            and g.get("reason")=="kira_exit" and g.get("mirror_failures")==0,"Exact guard completion")
    require(j.log_status(project/LOG)["completion_marker_only"],"Exact log completion")
    detail["log_sha256"]=digest(project/LOG)
    try:
        path,actual=api.find_master_list(project,F)
        actual=set(actual);base=set(plan["preferred"])
        detail.update(master_source=str(path),master_sha256=digest(path),actual_count=len(actual),
                      missing_masters=sorted(base-actual),extra_masters=sorted(actual-base),
                      exact_set_match=actual==base)
        require(actual==base,"Exact reduction master mismatch")
        # The exporter may retain or strip the mandatory file's suffix.
        paths=sorted((project/"results"/F).glob("kira_mandatory*.inc"))
        detail["export_candidates"]=[str(p) for p in paths]
        require(len(paths)==1,"Expected unique mandatory FORM export")
        p=paths[0];detail.update(form_source=str(p),form_sha256=digest(p))
        detail["audit"]=audit_export(p,plan["mandatory"],plan["preferred"])
        require(detail["audit"]["all_extra_reduced"],"Incomplete explicit target reduction")
    except (ValueError,OSError,TypeError,sp.PolynomialError) as exc:
        detail["review_reason"]=str(exc)
        return "EXPORT_REVIEW_REQUIRED",detail
    return "VERIFIED",detail


def run(args):
    from examples import three_loop_master_basis_batch_controller as c
    from examples import three_loop_stage4_promotion_review as review
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop import master_basis_api as api
    from three_loop.master_basis_batch import atomic_json
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    start=time.monotonic()
    old=review.scoped(c.AUDIT_DIR/j.NAME,c.AUDIT_DIR);require(digest(old)==j.SHA,"Inventory pin")
    inv=read(old);plan=j.validate_inventory(inv)
    pins=j.historical_pins(c.ROOT,inv,old,review)
    prior=review.scoped(c.AUDIT_DIR/NAME,c.AUDIT_DIR);require(digest(prior)==SHA,"Joint report pin")
    record=read(prior);validate_joint(record,plan)
    require(record["historical_pins"]==pins,"Inherited pin scope mismatch")
    pins[str(prior)]=SHA
    c._cache_registry_once()
    sched=build_master_basis_schedule(load_topologies())
    require(sched["audit_pass"] and sched["master_basis_complete_family_count"]==45
            and sched["complete_diagram_coverage"]==72 and sched["open_mathematical_reviews"]==[F]
            and not c._load_deferred()["active"],"Registry coverage")
    spec=api.build_family_spec(F)
    require(spec.master_basis_id=="VP03_final17" and api.build_family_spec("VP05_full").master_basis_id=="VP05_final63",
            "Registry basis changed")
    previous=c.ROOT/"output"/"kira_vp03_full_stage5_joint_union_r8s4d1"
    require(previous.resolve()==Path(record["project"]).resolve(),"Joint project identity")
    st,detail=j.state(previous,plan,api,spec)
    require(st=="COMPLETED" and detail==record["detail"] and digest(previous/j.RECEIPT)==INPUT_SHA,
            "Actual prior joint project mismatch")
    for f in (*j.INPUTS,j.RECEIPT,j.LOG,"standard_guard_exit.json"):
        p=review.scoped(previous/f,previous);pins[str(p)]=digest(p)
    p=review.scoped(detail["master_source"],previous);pins[str(p)]=MASTER_SHA
    j.verify_pins(pins)
    no_wsl_solver_or_guard()
    project=c.ROOT/"output"/"kira_vp03_full_stage5_exact_union_r8s4d1"
    st,detail=state(project,plan,api,spec)
    report=c.AUDIT_DIR/f"three_loop_stage5_vp03_exact_union_{time.time_ns()}.json"
    if st=="NEW":
        require(shutil.disk_usage(c.ROOT).free>=50_000_000_000,"SSD reserve")
        project.mkdir(exist_ok=False)
        api.export_kira_project(spec,project,seed=api.Seed(8,4,1),solver="ordinary",
            mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt",clean=False)
        (project/"jobs.yaml").write_text(render_jobs(api,spec),encoding="utf-8",newline="\n")
        for f,key in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
            (project/f).write_text("\n".join(plan[key])+"\n",encoding="utf-8",newline="\n")
        atomic_json(project/RECEIPT,{"plan":plan,"joint_sha256":SHA,
                                     "inputs":{f:digest(project/f) for f in INPUTS}})
        st,detail=state(project,plan,api,spec)
    def save():
        verified=st=="VERIFIED"
        status="VP03_EXACT_REDUCTION_VERIFIED" if verified else "VP03_EXACT_UNION_"+st
        atomic_json(report,{"schema_version":1,"status":status,"state":st,
            "detail":detail,"project":str(project),"plan":plan,"evidence":pins,
            "input_receipt_sha256":digest(project/RECEIPT),"solver":"ordinary",
            "actual_reduction_proven":verified,"coefficient_field":"QQ(d,z); m2=1",
            "independent_ibp_replay":False,"global_independence_proven":False,
            "registry_mutated":False,"elapsed_s":time.monotonic()-start})
        summary={k:v for k,v in (detail or {}).items() if k!="audit"}
        if detail and "audit" in detail:summary["audit"]={k:v for k,v in detail["audit"].items() if k!="rules"}
        print("VP03_EXACT_UNION_REPORT",str(report),flush=True)
        print(status,json.dumps(summary),flush=True)
    print("VP03_EXACT_UNION_PLAN seed=r8s4d1 mandatory=37 preferred=17 symbolic=true firefly=false",flush=True)
    save()
    if st=="PREPARED" and not args.prepare_only:
        no_wsl_solver_or_guard()
        rc=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
            "--project",str(project.resolve()),"--log",LOG,"--seconds",str(args.seconds)],cwd=c.ROOT).returncode
        st,detail=state(project,plan,api,spec)
        require(st in ("STOPPED","VERIFIED","EXPORT_REVIEW_REQUIRED") and (rc==0)==(st!="STOPPED"),
                "Guard return mismatch")
    j.verify_pins(pins)
    save()
    return 2 if st in ("STOPPED","EXPORT_REVIEW_REQUIRED") else 0


def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    p=argparse.ArgumentParser()
    p.add_argument("--seconds",type=int,default=7200)
    p.add_argument("--prepare-only",action="store_true")
    args=p.parse_args()
    require(10<=args.seconds<=43200,"Time ceiling")
    with _controller_lock():return run(args)


if __name__=="__main__":
    raise SystemExit(main())
