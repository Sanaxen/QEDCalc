"""Read-only VP05 stopped s trial inventory; never launch solver or read incomplete masters as proof."""
import json,os,re,shutil,time
from pathlib import Path
from examples import three_loop_stage5_vp05_s_trial as s
c,cc,v,r,F=s.c,s.cc,s.v,s.r,s.F
STOP_SHA="29531f453f3e2e6616f71613f9cefd35c113989d32fa1536b6479a0c8d952e4d"
GAPS={202,203,204,205,206,207,228,229,230,231,234,237,238,239}
def verify_stop(q):
    v.require(q["reason"]=="host_stop" and q["success"] is False and q["kira_returncode"]==-15 and q["elapsed_s"]==17038.350173715 and q["mirror_failures"]==0,"Stop scope")
def sector(k):
    return sum(1<<i for i,x in enumerate(map(int,k.split("[")[1].rstrip("]").split(","))) if x>0)
def inventory(project):
    groups={};largest=[];errors=[]
    for root,dirs,files in os.walk(project,followlinks=False,onerror=lambda e:errors.append(str(e))):
        for name in list(dirs)+files:
            p=Path(root)/name
            v.require(not p.is_symlink() and not (hasattr(p,"is_junction") and p.is_junction()),"Linked runtime path")
        for name in files:
            p=Path(root)/name
            rel=p.relative_to(project)
            size=p.stat().st_size
            key=rel.parts[0]
            groups[key]=groups.get(key,0)+size
            largest.append((size,rel.as_posix()))
    v.require(not errors,"Inventory walk failed")
    return {"logical_bytes_by_top_level":groups,"file_count":len(largest),"largest_files":sorted(largest,reverse=True)[:30]}
def metrics(path,fields):
    extrema={k:{"min":None,"max":None} for k in fields};last=None;n=0
    with path.open(encoding="utf-8") as f:
        for line in f:
            q=json.loads(line);n+=1;last=q
            for k in fields:
                x=q.get(k)
                if isinstance(x,(int,float)) and not isinstance(x,bool):
                    a=extrema[k];a["min"]=x if a["min"] is None else min(a["min"],x);a["max"]=x if a["max"] is None else max(a["max"],x)
    v.require(n>0,"Empty metrics")
    return {"samples":n,"extrema":extrema,"last":last}
def main():
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={F},"Registry scope")
        parent=c.AUDIT_DIR/s.REPORT
        v.require(v.digest(parent)==s.SHA,"Parent SHA")
        d=v.load(parent);pins=dict(d["evidence"]);r.check_pins(pins)
        pre=c.AUDIT_DIR/s.l.REPORT
        v.require(v.digest(pre)==s.l.SHA,"Preflight SHA")
        p=v.load(pre)
        v.require(v.digest(c.DEFERRED_PATH)==p["ledger_sha256"],"Ledger SHA")
        rows={x["seed"]:x for x in d["rows"]}
        output=c.ROOT/"output"
        pins.update(s.audit_d(output,p,rows))
        project=r.plain(output/"kira_vp05_full_stage5_s_trial_r8s6d2",output)
        original=r.plain(Path(rows[s.SEED]["project"]),output)
        v.require(not (project/"standard_guard_running.lock").exists(),"Active guard")
        inputs={f:v.digest(r.plain(original/f,original)) for f in r.INPUTS}
        v.require(all(d["evidence"].get(str(original/f))==inputs[f] for f in r.INPUTS[:-1]),"Original inputs")
        r.verify_inputs(project,inputs)
        receipt=r.plain(project/"standard_guard_exit.json",project)
        v.require(v.digest(receipt)==STOP_SHA,"Stop receipt SHA");verify_stop(v.load(receipt))
        paths=[receipt,project/"standard_guard_host_stop",project/"standard_guard_metrics.jsonl",project/"standard_guard_host_metrics.jsonl",project/"kira_vp05_stage5_s_trial.log"]
        for path in paths:
            r.plain(path,project);pins[str(path)]=v.digest(path)
        v.require(paths[1].read_text().strip()=="disk reserve","Host stop cause")
        raw=paths[-1].read_text(encoding="utf-8",errors="replace")
        progress=re.findall(r"Generate equations for topology VP05_full, sector (\d+) \((\d+) of (\d+)\)",raw)
        v.require(progress and progress[-1]==("204","28","91"),"Last sector")
        wsl=metrics(paths[2],["ram_bytes","swap_bytes","free_bytes"])
        host=metrics(paths[3],["free_bytes","physical_available_bytes","commit_available_bytes"])
        v.require(host["last"]["reason"]=="disk reserve" and host["last"]["free_bytes"]<r.FLOOR,"Host disk metrics")
        history=s.l.p.SOURCE
        v.require(v.digest(history)==s.l.p.SHA,"History SHA")
        h=v.load(history)
        missing=[x for x in h["boundaries"] if x["seed"]==s.SEED and not x["local_evidence_present"]]
        v.require(len(missing)==14 and {x["sector"] for x in missing}==GAPS,"Gap scope")
        candidate=p["candidate_masters"]
        v.require(len(candidate)==len(set(candidate))==63,"Candidate scope")
        gaps=[{"sector":x["sector"],"targets":[k for k in candidate if sector(k)==x["sector"]],"candidate_count":x["candidate_count"],"classification":x["classification"],"historical_detail":x,"candidate_subsectors":sorted({sector(k) for k in candidate if sector(k)&x["sector"]==sector(k)})} for x in missing]
        v.require(all(len(x["targets"])==x["candidate_count"] for x in gaps),"Gap target count")
        for f,hsh in inputs.items():pins[str(project/f)]=hsh
        pins[str(history)]=s.l.p.SHA
        payload={"status":"VP05_S_STOP_INVENTORY_NOT_CLOSURE","stop":v.load(receipt),"wsl_metrics":wsl,"host_metrics":host,"last_sector":204,"progress":progress,"runtime_inventory":inventory(project),"free_bytes_now":shutil.disk_usage(output).free,"gaps":gaps,"evidence":pins,"full_closure_proven":False,"kira_executed":False}
        r.check_pins(pins)
        dest=c.AUDIT_DIR/f"three_loop_stage5_vp05_s_stop_inventory_{time.time_ns()}.json"
        with dest.open("x",encoding="utf-8") as f:json.dump(payload,f,indent=2,ensure_ascii=False)
        print("VP05_S_STOP_INVENTORY_NOT_CLOSURE",json.dumps({k:payload[k] for k in ("last_sector","free_bytes_now","runtime_inventory","wsl_metrics","host_metrics")}),flush=True)
        print("VP05_S_STOP_INVENTORY_REPORT",dest,flush=True)
if __name__=="__main__":main()
