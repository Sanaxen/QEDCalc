"""Expand true FORM residuals into a guarded VP03 exact-reduction target list."""
from __future__ import annotations
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
import sympy as sp
from examples import three_loop_stage5_vp03_exact_union as e
from examples import three_loop_stage5_vp03_joint_union as j
from examples.three_loop_stage5_vp03_inventory import describe
from three_loop.kira_form_parser import iter_kira_form_rules

F=e.F
NAME="three_loop_stage5_vp03_exact_union_1798603042983343200.json"
SHA="1e96fc895c99695800e80f544989543f2468cb255b45360750b9e21d4e888608"
FORM_SHA="3487044b8f6563d6ddc3d1671dc76ef3ebf45c9b30e48f61d8cec0a5e1295b05"
GUARD_SHA="f38450139a5270c34227d2c7538bc8c6c4986e5573f0eaa45fdc458c14e25d42"
LOG_SHA="9a307e49cb9ddf88fb894acd54076066fc71dcace738efa59fa2df13bb8ca462"
INPUT_SHA="e1032f27620363fbe98ca81036b7ac041004eef0750ad7bad91ad2d1bb8cce10"
LOG="vp03_residual_union.log"
RECEIPT="vp03_residual_input_receipt.json"
INPUTS=j.INPUTS
require=j.require
digest=j.digest
read=j.read


def validate_prior(record,plan):
    d=record["detail"];g=d["guard"]
    require(record["status"]=="VP03_EXACT_UNION_EXPORT_REVIEW_REQUIRED"
            and record["state"]=="EXPORT_REVIEW_REQUIRED" and record["plan"]==plan
            and record["actual_reduction_proven"] is False and record["global_independence_proven"] is False
            and record["registry_mutated"] is False and record["solver"]=="ordinary",
            "Prior exact report identity")
    require(g["success"] is True and g["kira_returncode"]==0 and g["reason"]=="kira_exit"
            and g["mirror_failures"]==0 and d["actual_count"]==17 and d["exact_set_match"] is True
            and not d["missing_masters"] and not d["extra_masters"],"Prior Kira result")
    require(d["form_sha256"]==FORM_SHA and d["master_sha256"]==e.MASTER_SHA
            and d["log_sha256"]==LOG_SHA and d["guard_sha256"]==GUARD_SHA
            and record["input_receipt_sha256"]==INPUT_SHA
            and d["review_reason"]=="Noncanonical RHS: VP03_full[0,0,1,2,2,1,-1,0,0,0,0,0]",
            "Prior output pin mismatch")


def normalize(values):
    values={k:sp.cancel(c) for k,c in values.items()}
    return {k:v for k,v in values.items() if v!=0}


def output_terms(values):
    return [{"integral":k,"coefficient":str(v)} for k,v in sorted(values.items())]


def analyze(path,mandatory,preferred,original):
    """Exact substitution on the exported finite rule graph, not independent IBP replay."""
    masters=set(preferred);allowed=set(mandatory);required=set(original)-masters
    require(len(masters)==17 and len(original)==37 and len(required)==20
            and set(original)<=allowed and len(allowed)==len(mandatory),"Rule scope")
    direct={};raw={};seen=set()
    for rule in iter_kira_form_rules(path,family=F):
        lhs=e.fmt(rule.lhs)
        require(lhs in allowed and lhs not in seen,"Unexpected/duplicate LHS: "+lhs)
        seen.add(lhs)
        require(rule.terms or rule.is_zero,"Invalid scalar RHS: "+lhs)
        values={}
        for t in rule.terms:
            rhs=e.fmt(t.integral)
            require(describe(rhs,12,127)["physical_subsector"],"RHS outside physical sectors")
            values[rhs]=values.get(rhs,sp.Integer(0))+e.exact_coeff(t.coefficient_form)
        values=normalize(values)
        if lhs in masters:
            require(values=={lhs:sp.Integer(1)},"Master identity changed: "+lhs)
            continue
        direct[lhs]=values
        raw[lhs]=rule.rhs_form
    memo={}
    def expand(key,active):
        if key in masters or key not in direct:return {key:sp.Integer(1)}
        require(key not in active,"Cyclic FORM dependency: "+key)
        if key in memo:return memo[key]
        ans={}
        for rhs,c in direct[key].items():
            for q,b in expand(rhs,active|{key}).items():
                ans[q]=ans.get(q,sp.Integer(0))+c*b
        memo[key]=normalize(ans)
        return memo[key]
    roots={};frontier=set();covered=0
    for lhs in sorted(required & set(direct)):
        values=expand(lhs,set())
        residual=sorted(set(values)-masters)
        frontier.update(residual)
        covered+=not residual
        roots[lhs]={"terms":output_terms(values),"residual":residual}
    missing=sorted(required-set(direct))
    return {"required":20,"covered":covered,"missing_original_rules":missing,
            "frontier":sorted(frontier),"all_extra_reduced":covered==20 and not missing,
            "direct_rules":{k:{"terms":output_terms(v),"rhs_form":raw[k]} for k,v in direct.items()},
            "original_rules":roots,"exported_nonmaster_rules":len(direct)}


def expansion_plan(original,audit):
    require(not audit["missing_original_rules"],"Original requested rule missing; inspect export")
    frontier=audit["frontier"]
    require(frontier and len(frontier)<=128,"Unexpected frontier size")
    mandatory=sorted(set(original["mandatory"])|set(frontier))
    require(len(mandatory)>37,"No new target")
    # Full top-sector double-dot envelope, justified by actual prior log.
    for k in mandatory:
        p=describe(k,12,127)
        require(p["physical_subsector"] and p["r"]<=9 and p["s"]<=4 and p["d"]<=2,
                "Target outside bounded r9s4d2: "+k)
    return {"seed":"r9s4d2","top_sector":127,"solver":"ordinary",
            "original":original["mandatory"],"preferred":original["preferred"],
            "frontier":frontier,"mandatory":mandatory}


def render_jobs(api,spec):
    return api.render_jobs_yaml(spec,api.Seed(9,4,2),solver="ordinary",
        mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt")+(
        "  - kira2form:\n      target:\n        - [VP03_full,mandatory.txt]\n")


def state(project,plan,api,spec):
    if not project.exists():return "NEW",None
    from examples.three_loop_stage5_vp05_s_local_candidate_check import ordinary_path
    ordinary_path(project)
    rec=read(project/RECEIPT)
    require(rec["plan"]==plan and rec["prior_sha256"]==SHA and set(rec["inputs"])==set(INPUTS),
            "Residual input receipt")
    for f,h in rec["inputs"].items():
        ordinary_path(project/f)
        require(digest(project/f)==h,"Changed residual input "+f)
    require((project/"jobs.yaml").read_text(encoding="utf-8")==render_jobs(api,spec),"Residual jobs")
    for f,key in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
        require((project/f).read_text(encoding="utf-8").splitlines()==plan[key],"Target list changed")
    require(not (project/"standard_guard_running.lock").exists(),"Active guard")
    guard=project/"standard_guard_exit.json"
    if not guard.exists():
        files={p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}
        require(files==set(INPUTS)|{RECEIPT},"Preserve incomplete project")
        return "PREPARED",None
    g=read(guard);detail={"guard":g,"guard_sha256":digest(guard)}
    if not g.get("success"):return "STOPPED",detail
    require(g.get("success") is True and g.get("kira_returncode")==0
            and g.get("reason")=="kira_exit" and g.get("mirror_failures")==0,"Residual guard completion")
    require(j.log_status(project/LOG)["completion_marker_only"],"Residual log completion")
    detail["log_sha256"]=digest(project/LOG)
    try:
        path,actual=api.find_master_list(project,F)
        actual=set(actual);base=set(plan["preferred"])
        detail.update(master_source=str(path),master_sha256=digest(path),actual_count=len(actual),
                      missing_masters=sorted(base-actual),extra_masters=sorted(actual-base),
                      exact_set_match=actual==base)
        paths=sorted((project/"results"/F).glob("kira_mandatory*.inc"))
        detail["export_candidates"]=[str(p) for p in paths]
        require(len(paths)==1,"Expected unique residual FORM export")
        p=paths[0];detail.update(form_source=str(p),form_sha256=digest(p))
        detail["audit"]=analyze(p,plan["mandatory"],plan["preferred"],plan["original"])
        require(actual==base,"Residual master mismatch")
        require(detail["audit"]["all_extra_reduced"],"Remaining original-rule dependencies")
    except (ValueError,OSError,TypeError,sp.PolynomialError,RecursionError) as exc:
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
    original=j.validate_inventory(read(old))
    prior=review.scoped(c.AUDIT_DIR/NAME,c.AUDIT_DIR);require(digest(prior)==SHA,"Prior exact report pin")
    record=read(prior);validate_prior(record,original)
    pins={}
    for p,h in record["evidence"].items():
        path=review.scoped(p,c.ROOT/"output")
        require(str(path)==p,"Evidence scope mismatch")
        pins[p]=h
    require(len(pins)==49,"Inherited evidence count")
    pins[str(prior)]=SHA
    c._cache_registry_once()
    sched=build_master_basis_schedule(load_topologies())
    require(sched["audit_pass"] and sched["master_basis_complete_family_count"]==45
            and sched["complete_diagram_coverage"]==72 and sched["open_mathematical_reviews"]==[F]
            and not c._load_deferred()["active"],"Registry coverage")
    spec=api.build_family_spec(F)
    require(spec.master_basis_id=="VP03_final17" and api.build_family_spec("VP05_full").master_basis_id=="VP05_final63",
            "Registry basis changed")
    previous=c.ROOT/"output"/"kira_vp03_full_stage5_exact_union_r8s4d1"
    require(previous.resolve()==Path(record["project"]).resolve(),"Exact project identity")
    st,detail=e.state(previous,original,api,spec)
    require(st=="EXPORT_REVIEW_REQUIRED" and detail==record["detail"]
            and digest(previous/e.RECEIPT)==INPUT_SHA,"Actual prior exact output mismatch")
    for f in (*e.INPUTS,e.RECEIPT,e.LOG,"standard_guard_exit.json"):
        p=review.scoped(previous/f,previous);pins[str(p)]=digest(p)
    for key,h in (("master_source",e.MASTER_SHA),("form_source",FORM_SHA)):
        p=review.scoped(detail[key],previous);pins[str(p)]=h
    j.verify_pins(pins)
    no_wsl_solver_or_guard()
    form=review.scoped(detail["form_source"],previous)
    before=analyze(form,original["mandatory"],original["preferred"],original["mandatory"])
    print("VP03_RESIDUAL_SOURCE",json.dumps({k:v for k,v in before.items()
          if k not in ("direct_rules","original_rules")}),flush=True)
    report=c.AUDIT_DIR/f"three_loop_stage5_vp03_residual_union_{time.time_ns()}.json"
    if before["all_extra_reduced"]:
        j.verify_pins(pins)
        atomic_json(report,{"status":"VP03_RESIDUAL_UNION_VERIFIED","state":"VERIFIED",
            "source_audit":before,"evidence":pins,"actual_reduction_proven":True,
            "independent_ibp_replay":False,"global_independence_proven":False,"registry_mutated":False})
        print("VP03_RESIDUAL_UNION_REPORT",str(report),flush=True)
        return 0
    try:plan=expansion_plan(original,before)
    except ValueError as exc:
        atomic_json(report,{"status":"VP03_RESIDUAL_PLAN_REVIEW_REQUIRED","state":"PLAN_REVIEW_REQUIRED",
            "source_audit":before,"evidence":pins,"reason":str(exc),"actual_reduction_proven":False,
            "global_independence_proven":False,"registry_mutated":False})
        print("VP03_RESIDUAL_UNION_REPORT",str(report),flush=True)
        print("VP03_RESIDUAL_PLAN_REVIEW_REQUIRED",str(exc),flush=True)
        return 2
    project=c.ROOT/"output"/"kira_vp03_full_stage5_residual_union_r9s4d2"
    st,detail=state(project,plan,api,spec)
    print("VP03_RESIDUAL_PLAN",json.dumps({"seed":plan["seed"],"mandatory":len(plan["mandatory"]),
          "frontier":len(plan["frontier"]),"preferred":17}),flush=True)
    if st=="NEW":
        require(shutil.disk_usage(c.ROOT).free>=50_000_000_000,"SSD reserve")
        project.mkdir(exist_ok=False)
        api.export_kira_project(spec,project,seed=api.Seed(9,4,2),solver="ordinary",
            mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt",clean=False)
        (project/"jobs.yaml").write_text(render_jobs(api,spec),encoding="utf-8",newline="\n")
        for f,key in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
            (project/f).write_text("\n".join(plan[key])+"\n",encoding="utf-8",newline="\n")
        atomic_json(project/RECEIPT,{"plan":plan,"prior_sha256":SHA,
                                     "inputs":{f:digest(project/f) for f in INPUTS}})
        st,detail=state(project,plan,api,spec)
    def save():
        verified=st=="VERIFIED";status="VP03_RESIDUAL_UNION_"+st
        atomic_json(report,{"schema_version":1,"status":status,"state":st,
            "source_audit":before,"detail":detail,"project":str(project),"plan":plan,
            "evidence":pins,"input_receipt_sha256":digest(project/RECEIPT),
            "actual_reduction_proven":verified,"coefficient_field":"QQ(d,z); m2=1",
            "independent_ibp_replay":False,"global_independence_proven":False,
            "registry_mutated":False,"elapsed_s":time.monotonic()-start})
        summary={k:v for k,v in (detail or {}).items() if k!="audit"}
        if detail and "audit" in detail:summary["audit"]={k:v for k,v in detail["audit"].items()
            if k not in ("direct_rules","original_rules")}
        print("VP03_RESIDUAL_UNION_REPORT",str(report),flush=True)
        print(status,json.dumps(summary),flush=True)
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
