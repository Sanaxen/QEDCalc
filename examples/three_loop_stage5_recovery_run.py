"""Pinned Stage5-A initial closure retry. Preserve old projects and resume completed boundaries."""
from __future__ import annotations
import json
import os
import shutil
import subprocess
import sys
from argparse import Namespace
from pathlib import Path
from examples import three_loop_stage5_recovery_preflight as pre
from examples import three_loop_stage4_promotion_review as v
from examples import three_loop_master_basis_batch_controller as c
from examples import three_loop_master_basis_candidate_closure as cc
from three_loop import master_basis_api as api
from three_loop.master_basis_batch import atomic_json

REPORT="three_loop_stage5_recovery_preflight_1796425315299783700.json"
REPORT_SHA="ebbc58ce023af4f5657982b5799c85813cbc12ca8013c9f430226ecd9e18ebc0"
INPUTS=("jobs.yaml","config/integralfamilies.yaml","config/kinematics.yaml",
        cc.MANDATORY_NAME,"qedcalc_master_basis_manifest.json")
FLOOR=50*10**9
RUN_ID="stage5a_1796425315299783700"

def require(ok,msg):
    v.require(ok,msg)

def plain(path,root):
    path=Path(path)
    p=v.scoped(path,root)
    require(p==path.absolute() and not path.is_symlink()
            and not (hasattr(path,"is_junction") and path.is_junction()),"Linked path: "+str(path))
    return p

def check_pins(pins):
    for path,digest in pins.items():
        p=Path(path)
        require(p.is_file() and v.digest(p)==digest,"Evidence changed: "+str(p))

def completed(project):
    receipt=project/"standard_guard_exit.json"
    if not receipt.is_file():
        return False
    return pre.receipt_state(v.load(receipt),True)=="COMPLETED"

def archive_path(project):
    return project.with_name(RUN_ID+"_"+project.name)

def pinned_project_inputs(project,pins):
    required={str(project/f) for f in INPUTS[:-1]}
    require(required<=set(pins),"Incomplete input pins")
    return {f:pins[str(project/f)] for f in INPUTS[:-1]}

def verify_inputs(project,pins):
    for f,h in pins.items():
        require(v.digest(plain(project/f,project))==h,"Project input changed: "+str(project/f))

def load_original(report):
    require(v.digest(report)==REPORT_SHA,"Unexpected preflight report SHA")
    d=v.load(report)
    require(d["status"]=="READ_ONLY_NOT_RELEASE" and d["schema_version"]==1,"Report identity")
    rows={x["family"]:x for x in d["families"]}
    require(len(d["families"])==len(rows)==4 and set(rows)==set(pre.TARGETS),"Report family scope")
    require(all(x["status"]=="RECOVERY_PLAN_REVIEW" for x in rows.values()),"Blocked preflight")
    return d,rows

def validate_original(row,output):
    family=row["family"]
    baseline=cc._parse_seed(row["baseline"])
    envelope=cc._parse_seed(row["envelope"])
    require(baseline.tag=="r9s3d0" and envelope.tag=="r9s4d2","Unexpected seed scope")
    require(len(row["boundaries"])==3 and {r["seed"] for r in row["boundaries"]}==
            {s.tag for s in envelope.one_axis_extensions()},"Boundary scope")
    pins={x["path"]:x["sha256"] for x in row["evidence"]}
    require(len(pins)==len(row["evidence"]),"Duplicate pin")
    for r in row["boundaries"]:
        project=Path(r["project"])
        require(project==cc._project(family,"masters",baseline,cc._parse_seed(r["seed"])).resolve()
                and project.parent==output,"Project scope")
        require(r["state"] in ("COMPLETED","HISTORICAL_RAM_STOP","PREPARED_ONLY"),"Unknown state")
        require((r["seed"]==pre.TARGETS[family])==(r["state"]=="HISTORICAL_RAM_STOP"),"Stop seed mismatch")
        pinned_project_inputs(project,pins)
        if r["state"]=="COMPLETED":
            require(not r["missing_candidate"] and not r["new_masters"],"Original completed mismatch")
    return pins

def validate_scope(row):
    family=row["family"]
    baseline=cc._parse_seed(row["baseline"])
    args=Namespace(family=family,baseline_seed=baseline,solver="masters")
    result=cc._resolve(args)
    require(result[3].tag==row["envelope"] and len(result[7])==row["candidate_count"]
            and len(result[8])==row["target_count"],"Resolver changed")
    manifest=cc._manifest_path(family,"masters",baseline,result[3])
    m=v.load(manifest)
    require(m["closure_targets"]==result[8] and m["candidate_masters"]==result[7]
            and Path(m["union_reduction_audit"]).resolve()==result[2].resolve(),"Manifest scope changed")
    return args,result

def ensure_boundary(row,boundary,pins,output):
    project=Path(boundary["project"])
    state=boundary["state"]
    input_pins=pinned_project_inputs(project,pins)
    # Original completed artifacts must remain exactly as audited.
    if state=="COMPLETED":
        plain(project,output)
        check_pins({p:h for p,h in pins.items() if Path(p).is_relative_to(project)})
        require(completed(project),"Original completion lost")
        print("STAGE5_REUSE",row["family"],boundary["seed"],flush=True)
        return "COMPLETED"
    archive=archive_path(project)
    original={Path(p).relative_to(project):h for p,h in pins.items() if Path(p).is_relative_to(project)}
    if not archive.exists():
        plain(project,output)
        require(not (project/"standard_guard_running.lock").exists(),"Active guard lock")
        check_pins({str(project/p):h for p,h in original.items()})
        receipt=project/"standard_guard_exit.json"
        if state=="HISTORICAL_RAM_STOP":
            require(receipt.is_file() and pre.receipt_state(v.load(receipt),True)==state,"Historical stop changed")
        else:
            require(not receipt.exists() and not any((project/f).exists() for f in
                    ("results","sectormappings","tmp","standard_guard_host_metrics.jsonl",
                     "standard_guard_host_stop","kira_masters_candidate_closure.log")),"Prepared project changed")
        require(not archive.exists(),"Archive collision")
        project.rename(archive)
        print("STAGE5_ARCHIVE",str(project),str(archive),flush=True)
    plain(archive,output)
    check_pins({str(archive/p):h for p,h in original.items()})
    if not project.exists():
        # Copy only immutable solver inputs, never results or guard state.
        # Temporary directory makes a partially copied input set non-runnable.
        temp=project.with_name(RUN_ID+"_prepare_"+project.name)
        require(not temp.exists(),"Incomplete input preparation; review "+str(temp))
        temp.mkdir()
        for f in INPUTS:
            source=plain(archive/f,archive)
            target=temp/f
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)
        verify_inputs(temp,input_pins)
        require(v.digest(temp/INPUTS[-1])==v.digest(archive/INPUTS[-1]),"Project manifest copy mismatch")
        temp.rename(project)
    plain(project,output)
    verify_inputs(project,input_pins)
    require(v.digest(project/INPUTS[-1])==v.digest(archive/INPUTS[-1]),"Project manifest changed")
    require(not (project/"standard_guard_running.lock").exists(),"Active guard lock")
    if completed(project):
        print("STAGE5_REUSE_NEW_COMPLETION",row["family"],boundary["seed"],flush=True)
        return "COMPLETED"
    receipt=project/"standard_guard_exit.json"
    if receipt.exists():
        g=v.load(receipt)
        if g.get("success") is False and g.get("reason")=="time_stop" and g.get("kira_returncode") in (-15,-9):
            return "TIME_STOP_REVIEW"
        raise RuntimeError("Existing unsuccessful retry receipt: "+str(project))
    # No retry of incomplete or unreceipted solver runs.
    allowed={Path(f) for f in INPUTS}
    actual={p.relative_to(project) for p in project.rglob("*") if p.is_file()}
    require(actual==allowed and not any(p.is_symlink() or
            (hasattr(p,"is_junction") and p.is_junction()) for p in project.rglob("*")),
            "Unexpected retry runtime files: "+str(project))
    require(shutil.disk_usage(output).free>=FLOOR,"Disk reserve")
    print("STAGE5_RUN",row["family"],boundary["seed"],flush=True)
    proc=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
                         "--project",str(project),"--log","kira_masters_candidate_closure.log"],
                         cwd=c.ROOT)
    if proc.returncode==0 and completed(project):
        verify_inputs(project,input_pins)
        return "COMPLETED"
    if receipt.exists():
        g=v.load(receipt)
        if proc.returncode==126 and g.get("success") is False and g.get("reason")=="time_stop" and g.get("kira_returncode") in (-15,-9):
            return "TIME_STOP_REVIEW"
    raise RuntimeError("Retry failed or global resource stop: "+str(project)+" exit="+str(proc.returncode))

def run_family(row,pins,output):
    family=row["family"]
    # Non-project evidence is immutable until closure audit creation.
    projects=[Path(b["project"]) for b in row["boundaries"]]
    check_pins({p:h for p,h in pins.items() if not any(Path(p).is_relative_to(x) for x in projects)})
    args,resolved=validate_scope(row)
    states=[]
    for b in row["boundaries"]:
        state=ensure_boundary(row,b,pins,output)
        states.append({"seed":b["seed"],"state":state})
        print("STAGE5_BOUNDARY",family,b["seed"],state,flush=True)
        if state!="COMPLETED":
            return {"family":family,"status":state,"boundaries":states}
    # All three successful receipts plus exact inputs before standard finalize.
    for b in row["boundaries"]:
        p=Path(b["project"])
        require(completed(p),"Missing successful receipt")
        verify_inputs(p,pinned_project_inputs(p,pins))
        require(cc._read_integrals(p/cc.MANDATORY_NAME,family)==resolved[8],"Mandatory mismatch")
        api.find_or_infer_masters(p,family,mandatory_targets=resolved[8])
    stem=cc._stem(family,"masters",args.baseline_seed,resolved[3])
    audit=c.AUDIT_DIR/(stem+"_audit.json")
    txt=c.AUDIT_DIR/(stem+"_audit.txt")
    if not audit.exists():
        require(not txt.exists(),"Existing audit text without JSON")
        # Finalize is the existing standard closure implementation. Clear any
        # inherited controller event token; mismatches are reviewed separately.
        env={k:v for k,v in os.environ.items() if k not in ("QEDCALC_GUARD_TOKEN","QEDCALC_GUARD_EVENT")}
        code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_candidate_closure",
                   "--family",family,"--baseline-seed",row["baseline"],"--solver","masters","--finalize"],
                   cwd=c.ROOT,env=env).returncode
        require(code in (0,1) and audit.is_file(),"Closure finalize failed")
    a=v.load(audit)
    require(a["family"]==family and a["candidate_envelope"]==row["envelope"]
            and a["candidate_master_count"]==row["candidate_count"]
            and a["closure_target_count"]==row["target_count"],"Audit identity mismatch")
    # Reconcile saved audit rows with real, completed master sets.
    require(len(a["boundary_rows"])==3,"Audit row count")
    candidate=set(resolved[7])
    for b in row["boundaries"]:
        p=Path(b["project"])
        hits=[x for x in a["boundary_rows"] if x["seed"]==b["seed"]]
        require(len(hits)==1,"Audit seed mismatch")
        x=hits[0]
        path,masters,_=api.find_or_infer_masters(p,family,mandatory_targets=resolved[8])
        actual=set(masters)
        require(Path(x["project"]).resolve()==p and Path(x["masters_final"]).resolve()==path.resolve()
                and x["master_count"]==len(actual) and set(x["missing_candidate_masters"])==candidate-actual
                and set(x["new_masters"])==actual-candidate and x["stable"]==(actual==candidate),
                "Audit master set changed")
    if a.get("audit_pass") is not True or not a.get("stable_under_one_axis_extensions"):
        return {"family":family,"status":"CLOSURE_REVIEW","boundaries":states,"audit":str(audit),
                "audit_sha256":v.digest(audit)}
    ready=c._promotion_ready_path(family)
    if not ready.exists():
        c._record_promotion_ready(family,row["baseline"],basis_count=len(candidate),
            basis_source=str(resolved[6]),proof_mode="masters-initiate-union-plus-iterative-one-axis-closure",
            proof_audit=str(audit))
    checked=v.verify_ready(family,ready)
    return {"family":family,"status":"READY_EVIDENCE_MATCH","boundaries":states,"verification":checked}

def main():
    output=(c.ROOT/"output").resolve()
    report=c.AUDIT_DIR/REPORT
    original,rows=load_original(report)
    state_path=c.AUDIT_DIR/(RUN_ID+"_progress.json")
    with c._controller_lock():
        c._cache_registry_once()
        require(set(c.execution_families())==pre.DEFERRED,"Registry changed")
        require(v.digest(c.DEFERRED_PATH)==original["ledger_sha256"],"Deferral ledger changed")
        require(shutil.disk_usage(output).free>=FLOOR,"Disk reserve")
        # Explicit WSL check only for a requested computation, not idle polling.
        proc=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
        require(proc.returncode==1 and not proc.stdout.strip(),"Kira active or process check failed")
        progress={"schema_version":1,"source_sha256":REPORT_SHA,"families":{}}
        if state_path.exists():
            progress=v.load(state_path)
            require(progress["source_sha256"]==REPORT_SHA and set(progress["families"])<=set(rows),"Progress scope")
        for family,row in rows.items():
            pins=validate_original(row,output)
            # First invocation checks the entire original evidence before any move.
            if not any(archive_path(Path(b["project"])).exists() for b in row["boundaries"]):
                require(pre.inspect(family,pre.TARGETS[family],row["deferral"])==row,"Preflight changed")
                check_pins(pins)
            result=run_family(row,pins,output)
            progress["families"][family]=result
            atomic_json(state_path,progress)
            print("STAGE5_FAMILY",json.dumps({k:v for k,v in result.items() if k!="verification"}),flush=True)
        print("STAGE5_RECOVERY_RESULT",json.dumps({k:v["status"] for k,v in progress["families"].items()}),flush=True)
        print("STAGE5_RECOVERY_PROGRESS",state_path,flush=True)
        return 0 if all(x["status"]=="READY_EVIDENCE_MATCH" for x in progress["families"].values()) else 2

if __name__=="__main__":
    raise SystemExit(main())
