"""Guarded VP05 S-boundary sector checks, away from previously treated 202/203/204/228.
No global closure claim; retain all new and historical artifacts.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from examples.three_loop_stage5_vp05_closure_target_linkage import (
    ROOT, MANIFEST, MANIFEST_SHA, BOUND, BOUND_SHA, GAPS, key, keys, sector, load_pin, require)

LINK=ROOT/"vp05_stage5_closure_target_linkage"/"report_1798403418763058600.json"
LINK_SHA="c2ebae29e10e8ea41b3b7cc3ea2d413014d4ef9567180a75170da26731768c34"
DEFERRED={202,203,204,228}
STATUS="VP05_S_LOCAL_CANDIDATE_CHECK_NOT_GLOBAL_CLOSURE"
INPUTS=("jobs.yaml","config/integralfamilies.yaml","config/kinematics.yaml",
        "mandatory.txt","preferred.txt","qedcalc_master_basis_manifest.json")
LOG="vp05_s_local.log"

def fmt(k):return "VP05_full["+",".join(map(str,k))+"]"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def jobs(masters,gaps):
    require(len(masters)==63 and gaps==GAPS,"S scope")
    out=[]
    for s in sorted(gaps-DEFERRED,key=lambda x:(x.bit_count(),x)):
        exact=sorted(k for k in masters if sector(k)==s)
        cone=sorted(k for k in masters if sector(k)&s==sector(k))
        require(exact and set(exact)<=set(cone),"Empty exact-sector group")
        # For every sector in this cone, r = number of positive lines + dots.
        # Reducing the r ceiling to this maximum preserves the requested
        # seed envelope in the cone; s and d remain unchanged.
        out.append({"sector":s,"seed":[min(8,s.bit_count()+2),6,2],
                    "targets":[fmt(k) for k in exact],"preferred":[fmt(k) for k in cone]})
    return out

def compare(item,actual,masters):
    expected=keys(item["targets"]);actual=keys(actual)
    s=item["sector"];same={k for k in actual if sector(k)==s}
    return {"exact_sector_match":same==expected,"missing":[fmt(k) for k in sorted(expected-same)],
            "same_sector_extra":[fmt(k) for k in sorted(same-expected)],
            "outside_global_candidates":[fmt(k) for k in sorted(actual-masters)],
            "returned_masters":[fmt(k) for k in sorted(actual)]}

def read(p):return json.loads(p.read_text(encoding="utf-8"))
def state(project,item,masters,api):
    if not project.exists():return "NEW",None
    require(project.is_dir() and not project.is_symlink() and not (hasattr(project,"is_junction") and project.is_junction()),"Linked project")
    rec=read(project/"local_input_receipt.json")
    require(rec["item"]==item and rec["link_sha256"]==LINK_SHA and set(rec["inputs"])==set(INPUTS),"Input receipt")
    require(all(digest(project/f)==v for f,v in rec["inputs"].items()),"Project inputs changed")
    require(not (project/"standard_guard_running.lock").exists(),"Active solver lock")
    receipt=project/"standard_guard_exit.json"
    if not receipt.exists():
        files={x.relative_to(project).as_posix() for x in project.rglob("*") if x.is_file()}
        require(files==set(INPUTS)|{"local_input_receipt.json"},"Unreceipted/interrupted project: preserve "+str(project))
        return "PREPARED",None
    q=read(receipt)
    if q.get("success") is not True:
        return "STOPPED",{"guard":q,"guard_sha256":digest(receipt)}
    require(q.get("reason")=="kira_exit" and q.get("kira_returncode")==0 and q.get("mirror_failures")==0,"Guard completion")
    require("Total time:" in (project/LOG).read_text(encoding="utf-8",errors="replace"),"Missing completion marker")
    path,actual,mode=api.find_or_infer_masters(project,"VP05_full",mandatory_targets=item["targets"])
    detail=compare(item,actual,masters)
    detail.update({"guard":q,"guard_sha256":digest(receipt),"source":str(path),
                   "source_sha256":digest(path),"source_mode":mode,"log_sha256":digest(project/LOG)})
    return "COMPLETED",detail

def run(args):
    from examples import three_loop_stage5_vp05_203_conditional_angular as g
    from examples import three_loop_master_basis_batch_controller as c
    from three_loop import master_basis_api as api
    from three_loop.master_basis_batch import atomic_json
    start=time.monotonic()
    link=load_pin(LINK,LINK_SHA);manifest=load_pin(MANIFEST,MANIFEST_SHA);bound=load_pin(BOUND,BOUND_SHA)
    require(link["status"]=="VP05_CLOSURE_TARGET_LINKAGE_NOT_RETENTION" and link["counts"]["union_total"]==530
            and link["counts"]["formal_s_retention"]==0 and link["full_closure_proven"] is False,"Link receipt")
    masters=keys(manifest["candidate_masters"])
    require(masters==keys(manifest["closure_targets"]),"Manifest candidate scope")
    gaps={x["sector"] for x in bound["s_remaining"]}
    require(gaps=={x["sector"] for x in link["s_obligations"]}==GAPS,"S gap scope")
    pins=dict(link["evidence"]);pins[str(LINK)]=LINK_SHA
    g.b.r.check_pins(pins)
    c._cache_registry_once()
    require(set(c.execution_families())==set(c._load_deferred()["active"])=={"VP05_full"} and not c._promotion_ready_path("VP05_full").exists(),"Registry scope")
    proc=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
    require(proc.returncode==1 and not proc.stdout.strip() and not proc.stderr.strip(),"Kira process check")
    spec=api.build_family_spec("VP05_full")
    plan=jobs(masters,gaps)
    dest=ROOT/"vp05_stage5_s_local_candidate_check";dest.mkdir(exist_ok=True)
    records=[]
    runpath=dest/f"report_{time.time_ns()}.json"
    def save(stop=None):
        payload={"status":STATUS,"seed":"r8s6d2","records":records,"planned":plan,
                 "deferred_prior_analytic_sectors":sorted(DEFERRED),"stop":stop,
                 "local_exact_sector_matches":sum(x["state"]=="COMPLETED" and x["detail"]["exact_sector_match"] for x in records),
                 "formal_s_retention":0,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
        atomic_json(runpath,payload)
        return payload
    print("VP05_S_LOCAL_PLAN",json.dumps({"jobs":plan,"seconds_per_new_job":args.seconds,"deferred":sorted(DEFERRED)}),flush=True)
    stop=None
    for item in plan:
        g.j.check_host()
        s=item["sector"];project=ROOT/f"kira_vp05_full_stage5_s_local_cone_preferred_sec{s}"
        st,detail=state(project,item,masters,api)
        if st=="NEW":
            require(shutil.disk_usage(ROOT).free>=50_000_000_000,"SSD reserve")
            project.mkdir(exist_ok=False)
            api.export_kira_project(spec,project,seed=api.Seed(*item["seed"]),solver="masters",
                                    mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt",
                                    reduce_sectors=[s],top_level_sectors=[s],clean=False)
            for f,k in (("mandatory.txt","targets"),("preferred.txt","preferred")):
                (project/f).write_text("\n".join(item[k])+"\n",encoding="utf-8")
            atomic_json(project/"local_input_receipt.json",{"item":item,"link_sha256":LINK_SHA,
                         "inputs":{f:digest(project/f) for f in INPUTS}})
            st,detail=state(project,item,masters,api)
        if st=="PREPARED":
            print("VP05_S_LOCAL_START",json.dumps({"sector":s,"project":str(project),"seed":item["seed"]}),flush=True)
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
                 "--project",str(project.resolve()),"--log",LOG,"--seconds",str(args.seconds)],cwd=c.ROOT).returncode
            st,detail=state(project,item,masters,api)
            require(st in ("COMPLETED","STOPPED") and (code==0)==(st=="COMPLETED"),"Unexpected solver exit")
        rec={"sector":s,"project":str(project.resolve()),"state":st,"detail":detail,
             "input_receipt_sha256":digest(project/"local_input_receipt.json"),
             "input_sha256":read(project/"local_input_receipt.json")["inputs"]}
        records.append(rec);save()
        print("VP05_S_LOCAL_RESULT",json.dumps(rec),flush=True)
        if st=="STOPPED":
            q=detail["guard"]
            # Only verified local stop may advance to another isolated sector.
            if q.get("reason") not in ("ram_stop","time_stop") or q.get("kira_returncode") not in (-15,-9):
                stop="global_or_unknown_guard_stop";break
    g.b.r.check_pins(pins)
    payload=save(stop)
    print(STATUS,json.dumps({"completed":sum(r["state"]=="COMPLETED" for r in records),
          "local_exact_sector_matches":payload["local_exact_sector_matches"],
          "stopped":sum(r["state"]=="STOPPED" for r in records),"planned":len(plan),
          "path":str(runpath),"stop":stop,"elapsed_s":time.monotonic()-start}),flush=True)
    return 2 if stop else 0

def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    ap=argparse.ArgumentParser()
    ap.add_argument("--seconds",type=int,default=7200)
    args=ap.parse_args()
    require(10<=args.seconds<=43200,"Standard Kira diagnostic ceiling")
    with _controller_lock():return run(args)

if __name__=="__main__":raise SystemExit(main())
