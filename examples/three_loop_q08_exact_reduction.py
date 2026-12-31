"""Execute reviewed Q08 candidate only, verify 215 target dependency closure.

No changes to historical runs. A completed Kira receipt permits read-only
re-audit; an incomplete solver directory is preserved, not auto-restarted.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import time
import shutil
import sys

from examples import three_loop_q08_reduction_review as q
from three_loop import exact_master_coefficient_api as core

REVIEW_SHA="f897c3486f90afee7b151139ba2767b56ccbb651d09aae4404fc3aae4cb95079"
REVIEW_DIGEST="f8127868be2989cf38928c658f7c0c9e01616d061024090aecf2f9096787bf65"
REVIEW=q.OUT/("review_"+REVIEW_DIGEST+".json")
PIN=Path("data/three_loop_coefficient_demands/Q08/reduction_review.json")
JOB=q.OUT/"fresh_candidate"
RECEIPT="exact_kira_exit.json"
LOG="exact_kira.log"
STOP="exact_kira_host_stop"
LOCK="exact_kira_running.lock"
require=q.require


def validate_review(raw,files,masters):
    require(q.inv.sha(raw)==REVIEW_SHA,"review source hash mismatch")
    review=json.loads(raw)
    require(core.digest(review)==REVIEW_DIGEST and review["status"]=="Q08_REDUCTION_REVIEW_READY_NO_SOLVER"
            and review["preparation_fingerprint"]==q.FP and review["candidate"]==JOB.as_posix()
            and review["prepare_report_sha256"]==q.REPORT_SHA
            and review["canonical_projection_sha256"]==q.CANONICAL_SHA
            and review["mandatory_count"]==215 and review["registered_master_count"]==len(masters)==12
            and review["structural_export_closure_found"] is False and review["solver_executed"] is False
            and review["candidate_files"]==[{"path":n,"sha256":q.inv.sha(b)} for n,b in sorted(files.items())],
            "review scope differs")
    return review


def preflight(root):
    r,c,keys,masters,definition,kin=q.approved(root,q.inv.read_bytes(root/q.PREP/"prepare_report.json"),
                                                q.inv.read_bytes(root/q.PREP/"canonical_projection.json"))
    require(q.inv.sha(q.inv.read_bytes(root/q.PREP/"scalar_projection.json"))==c["scalar_sha256"],
            "projection scalar checkpoint mismatch")
    require(q.inv.sha(q.inv.read_bytes(root/q.PREP/"canonical_targets.txt"))==r["canonical_targets_sha256"],
            "projection target file mismatch")
    files,_=q.staged_files(definition,kin,keys,masters)
    raw=q.inv.read_bytes(root/REVIEW)
    require(raw==q.inv.read_bytes(root/PIN),"host and approved review differ")
    validate_review(raw,files,masters)
    project=root/JOB
    require(project.is_dir() and not project.is_symlink(),"missing or linked approved candidate directory")
    for n,b in files.items():
        p=project/n
        require(p.is_file() and not p.is_symlink() and p.read_bytes()==b,"candidate inputs differ: "+n)
    return project,keys,masters,files


def launch(root,project,hours):
    from three_loop.kira_wsl import wsl_path
    from examples.three_loop_stage5_vp05_native_resource_guard import sample
    def host_stop():
        return (sample()["commit_available"]<2*1024**3 or
                min(shutil.disk_usage(project).free,shutil.disk_usage(Path(root.anchor)).free)<50*10**9)
    require(not host_stop(),"insufficient host commit or disk reserve")
    require(not any((project/n).exists() for n in (RECEIPT,STOP,LOCK,LOG,"exact_kira_metrics.jsonl","results","tmp","sectormappings","pyred","firefly_saves","ff_save","firefly_saves_alt")),
            "existing solver state; preserve for review")
    script=root/"scripts/exact_coefficient_kira_guard.py"
    cmd=["wsl.exe","--cd",wsl_path(project),"--exec","python3",wsl_path(script)]
    if hours is not None:
        cmd+=["--hours",str(hours)]
    child=subprocess.Popen(cmd,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    stop=False
    try:
        while child.poll() is None:
            if host_stop():
                stop=True;break
            time.sleep(2)
    except (KeyboardInterrupt,Exception):
        stop=True
    if stop:
        with (project/STOP).open("x") as f:
            f.write("Windows host stop request\n")
        print("Q08_EXACT_KIRA_HOST_STOP_REQUESTED",flush=True)
        # Do not kill the Windows WSL client: the WSL guard stops/reaps its
        # dedicated Kira process group and writes the authoritative receipt.
    return child.wait()


def audit(project,keys,masters):
    r=q.inv.read_json(project/RECEIPT)
    require(r["success"] is True and r["reason"]=="kira_exit" and r["kira_returncode"]==0,
            "Kira did not complete; preserve existing project")
    result=project/"results"/q.F
    form=result/("kira_"+q.TARGET_FILE+".inc")
    require(form.is_file() and form.stat().st_size<=q.inv.MAX_READ,"expected bounded FORM export missing")
    coverage=q.inv.audit_form_graph(form,q.F,masters,keys|masters)
    lists=[]
    for name in ("masters","masters.final","master"):
        p=result/name
        if p.is_file():
            found=q.inv.key_file(p,q.F,allow_kira_comment=True)
            lists.append({"name":name,"count":len(found),"missing":[list(k) for k in sorted(masters-found)],
                          "extra":[list(k) for k in sorted(found-masters)],"sha256":q.inv.sha(q.inv.read_bytes(p))})
    return {"status":"Q08_FORM_TERMINAL_CLOSURE_READY_EXACT_REPLAY_REQUIRED" if coverage["closure"] else "Q08_FORM_CLOSURE_GAPS",
            "review_sha256":REVIEW_SHA,"preparation_fingerprint":q.FP,
            "guard":r,"guard_sha256":q.inv.sha(q.inv.read_bytes(project/RECEIPT)),
            "form":form.relative_to(project).as_posix(),"form_sha256":q.inv.sha(q.inv.read_bytes(form)),
            "coverage":coverage,"master_lists":lists,"exact_coefficient_synthesis_performed":False,
            "registry_promoted":False}


def main(root=q.inv.ROOT,hours=None,check_only=False):
    project,keys,masters,files=preflight(root)
    print("Q08_EXACT_REDUCTION_START",json.dumps({"candidate":str(project),"mandatory_count":215,
               "hours":hours,"check_only":check_only}),flush=True)
    if check_only and not (project/RECEIPT).exists():
        print("Q08_EXACT_REDUCTION_PREFLIGHT_PASS_NO_SOLVER",flush=True);return 0
    if not (project/RECEIPT).exists():
        code=launch(root,project,hours)
        require(code==0,"guard exited without successful solver completion")
    for n,b in files.items():
        require((project/n).read_bytes()==b,"candidate job modified")
    report=audit(project,keys,masters)
    path=project/("reduction_"+core.digest(report)+".json")
    raw=(json.dumps(report,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    if path.exists():
        require(path.read_bytes()==raw,"audit report conflict")
    else:
        path.write_bytes(raw)
    print("Q08_EXACT_REDUCTION_RESULT",json.dumps(report),flush=True)
    print("Q08_EXACT_REDUCTION_REPORT",json.dumps({"path":str(path),"sha256":q.inv.sha(raw)}),flush=True)
    return 0 if report["coverage"]["closure"] else 1


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--hours",type=int,choices=(2,12,24));p.add_argument("--check-only",action="store_true")
    a=p.parse_args();sys.exit(main(hours=a.hours,check_only=a.check_only))
