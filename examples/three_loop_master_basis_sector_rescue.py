"""Bounded isolated sector rescue after verified standard masters closure stop.
Local evidence only. Does not write standard completion audits.
"""
import json,subprocess,sys,time,hashlib
from pathlib import Path
from examples import three_loop_master_basis_sector_pilot as pilot
from examples import three_loop_master_basis_candidate_closure as closure
from three_loop.master_basis_api import export_kira_project,build_family_spec
from three_loop.master_basis_batch import atomic_json
from three_loop.integral_family_classification import ROOT

MAX_JOBS=12
MAX_SECONDS=900

def scope(family,project):
    project=Path(project).resolve()
    if project.parent!=(ROOT/"output").resolve():raise RuntimeError("Unexpected stop scope")
    prefix=f"kira_{family.lower()}_masters_candidate_closure_"
    if not project.name.startswith(prefix):return None
    baseline_tag,seed_tag=project.name[len(prefix):].split("_")
    baseline=closure._parse_seed(baseline_tag)
    seed=closure._parse_seed(seed_tag)
    receipt=project/"standard_guard_exit.json"
    end=json.loads(receipt.read_text(encoding="utf-8"))
    if end.get("success") is not False or end.get("reason") not in ("ram_stop","time_stop") or end.get("kira_returncode") not in (-15,-9):
        raise RuntimeError("Invalid source stop")
    matches=[]
    for path in closure.AUDIT_DIR.glob(f"three_loop_{family.lower()}_masters_{baseline_tag}_candidate_*_closure_manifest.json"):
        m=json.loads(path.read_text(encoding="utf-8"))
        if m.get("family")!=family or m.get("solver")!="masters" or m.get("baseline_seed")!=baseline_tag:continue
        if seed not in closure._parse_seed(m["candidate_envelope"]).one_axis_extensions():continue
        if not any(r["seed"]==seed_tag and Path(r["project"]).resolve()==project for r in m["boundaries"]):continue
        if closure._read_integrals(project/closure.MANDATORY_NAME,family)!=m["closure_targets"]:continue
        matches.append((path,m))
    if len(matches)!=1:raise RuntimeError("Ambiguous or missing stopped closure manifest")
    path,m=matches[0]
    targets=m["closure_targets"]
    candidate=m["candidate_masters"]
    if not set(candidate)<=set(targets):raise RuntimeError("Missing candidates")
    if closure._read_integrals(Path(m["candidate_master_file"]),family)!=candidate:raise RuntimeError("Candidate source changed")
    groups=pilot.group_targets(family,targets)
    candidates=pilot.group_targets(family,candidate)
    pins={str(p):pilot.sha(p) for p in (path,receipt,project/closure.MANDATORY_NAME,project/"jobs.yaml",project/"config/integralfamilies.yaml",project/"config/kinematics.yaml",Path(m["candidate_master_file"]),Path(m["source_union_target_file"]),Path(m["union_reduction_audit"]))}
    jobs=[{"seed":seed_tag,"sector":sec,"targets":ts,"preferred":candidates.get(sec,[])} for sec,ts in groups.items()]
    return baseline,m["candidate_envelope"],jobs,pins

def run(family,project):
    scoped=scope(family,project)
    if scoped is None:return {"status":"not_candidate_closure","jobs":0}
    baseline,envelope,jobs,pins=scoped
    key=hashlib.sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest()[:16]
    spec=build_family_spec(family)
    records=[];started=0
    # Retain diagnostics even if a later job fails; individual projects are immutable.
    report_path=closure.AUDIT_DIR/f"{family.lower()}_sector_rescue_{key}_{time.time_ns()}.json"
    def save():
        atomic_json(report_path,{"status":"STANDARD_SECTOR_RESCUE_NOT_CLOSURE","family":family,"baseline":baseline.tag,"envelope":envelope,"source_pins":pins,"planned":jobs,"records":records,"full_closure_proven":False})
    save()
    start=time.monotonic()
    for item in jobs:
        if any(pilot.sha(Path(p))!=h for p,h in pins.items()):raise RuntimeError("Rescue source changed")
        path=ROOT/"output"/f"kira_{family.lower()}_sector_rescue_{key}_{item['seed']}_sec{item['sector']}"
        if path.is_symlink():raise RuntimeError("Linked project")
        if not path.exists():
            if started>=MAX_JOBS or time.monotonic()-start>=MAX_SECONDS:break
            path.mkdir(exist_ok=False)
            seed=closure._parse_seed(item["seed"])
            preferred="preferred.txt" if item["preferred"] else None
            export_kira_project(spec,path,seed=seed,solver="masters",mandatory_file="mandatory.txt",preferred_masters_file=preferred,reduce_sectors=[item["sector"]],top_level_sectors=[item["sector"]],clean=False)
            for name,ts in (("mandatory.txt",item["targets"]),("preferred.txt",item["preferred"])):
                (path/name).write_text("\n".join(ts)+"\n",encoding="utf-8")
            atomic_json(path/"sector_pilot_manifest.json",{"item":item,"sha256":{f:pilot.sha(path/f) for f in pilot.FILES}})
        status,detail=pilot.state(path,item,family)
        if status=="prepared":
            remaining=int(MAX_SECONDS-(time.monotonic()-start))
            if started>=MAX_JOBS or remaining<10:break
            started+=1
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch","--project",str(path),"--log","sector_pilot.log","--seconds",str(remaining)],cwd=ROOT).returncode
            status,detail=pilot.state(path,item,family)
            if code!=0 or status!="completed":
                records.append({"item":item,"status":status,"detail":detail});save()
                if not (code==126 and status=="stopped" and detail.get("reason") in ("ram_stop","time_stop") and detail.get("kira_returncode") in (-15,-9)):
                    raise RuntimeError("Local rescue stopped; review global resources or execution failure")
                break
        elif status=="stopped":
            if detail.get("reason") not in ("ram_stop","time_stop") or detail.get("kira_returncode") not in (-15,-9):raise RuntimeError("Previous global stop requires review")
            records.append({"item":item,"status":status,"detail":detail});save();break
        if status!="completed":raise RuntimeError("Unexpected local state")
        actual=set(detail["all_masters"])
        detail["preferred_retained"]=sorted(set(item["preferred"]) & actual)
        detail["preferred_missing"]=sorted(set(item["preferred"]) - actual)
        detail["local_evidence_only"]=True
        records.append({"item":item,"status":status,"detail":detail});save()
        print("STANDARD_SECTOR_RESCUE_RESULT",json.dumps(records[-1]),flush=True)
    if any(pilot.sha(Path(p))!=h for p,h in pins.items()):raise RuntimeError("Rescue source changed")
    report={"status":"STANDARD_SECTOR_RESCUE_NOT_CLOSURE","family":family,"baseline":baseline.tag,"envelope":envelope,"source_pins":pins,"planned":jobs,"records":records,"full_closure_proven":False}
    path=report_path
    save()
    print("STANDARD_SECTOR_RESCUE",json.dumps({"report":str(path),"sha256":pilot.sha(path),"completed":sum(r["status"]=="completed" for r in records),"planned":len(jobs),"full_closure_proven":False}),flush=True)
    return {"status":report["status"],"report":str(path),"jobs":len(records)}
