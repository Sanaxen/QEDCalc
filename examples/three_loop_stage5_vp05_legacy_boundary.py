"""Review legacy VP05 standard jobs using pinned Stage5 preflight.
No solver execution, synthetic receipts, or modification of old evidence.
"""
import json,time,subprocess
from pathlib import Path
from examples import three_loop_stage5_vp05_preflight as p
c,cc,api,v,r,F=p.c,p.cc,p.api,p.v,p.r,p.F
REPORT="three_loop_stage5_vp05_preflight_1796593826462777000.json"
SHA="c38aaac24a2355bad68cf857d15395affa07ef0de63ffd242b97b5db23ec9d1f"
FATAL=("Validation failed:","terminate called","Segmentation fault","Traceback (most recent call last)","Killed","std::bad_alloc","Out of memory")
def log_status(text):
    if any(x.lower() in text.lower() for x in FATAL):return "FAILURE_MARKER"
    if "Total time:" not in text:return "NO_COMPLETION_MARKER"
    return "HISTORICAL_COMPLETION_MARKER"
def compare(candidate,actual,legacy):
    a,b=set(candidate),set(actual)
    return {"master_count":len(b),"missing":sorted(a-b),"extra":sorted(b-a),
            "manifest_match":a==b,"legacy_match":set(legacy)==b}
def main():
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={F},"Registry/ledger scope")
        report=c.AUDIT_DIR/REPORT
        v.require(v.digest(report)==SHA,"Preflight SHA changed")
        d=v.load(report)
        v.require(d["status"]=="VP05_STAGE5_PREFLIGHT_NOT_CLOSURE" and d["family"]==F and d["full_closure_proven"] is False and len(d["evidence"])==308,"Preflight scope")
        v.require(v.digest(c.DEFERRED_PATH)==d["ledger_sha256"],"Ledger changed")
        pins=dict(d["evidence"]);pins[str(report)]=SHA
        r.check_pins(pins)
        process=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
        v.require(process.returncode==1 and not process.stdout.strip() and not process.stderr.strip(),"Kira process check not clear")
        base=cc._parse_seed(d["baseline"]);env=cc._parse_seed(d["envelope"])
        candidate=d["candidate_masters"];legacy=d["legacy_candidate_masters"]
        v.require(len(set(candidate))==len(candidate)==63,"Candidate scope")
        rows=[]
        for seed in env.one_axis_extensions():
            project=r.plain(cc._project(F,"masters",base,seed),c.ROOT/"output")
            prior=next(x for x in d["standard_boundaries"] if x["seed"]==seed.tag)
            v.require(str(project)==prior["project"] and prior["mandatory_match"] and prior["receipt"] is None,"Project scope changed")
            v.require(not (project/"standard_guard_exit.json").exists() and not (project/"standard_guard_running.lock").exists(),"Modern guard state changed")
            mandatory=project/cc.MANDATORY_NAME
            v.require(set(cc._read_integrals(mandatory,F))==set(candidate),"Mandatory scope")
            logs=[]
            for path in sorted(project.glob("*.log")):
                r.plain(path,project)
                text=path.read_text(encoding="utf-8",errors="replace")
                status=log_status(text)
                logs.append({"path":str(path),"status":status,"tail":text.splitlines()[-12:]})
                pins[str(path)]=v.digest(path)
            row={"seed":seed.tag,"project":str(project),"logs":logs,"status":"HISTORICAL_COMPLETION_UNVERIFIED"}
            # Only compare actual master files, never infer from log-only text.
            try:
                path,actual=api.find_master_list(project,F)
                r.plain(path,project)
                row.update(compare(candidate,actual,legacy),master_source=str(path))
                pins[str(path)]=v.digest(path)
                if any(x["status"]=="HISTORICAL_COMPLETION_MARKER" for x in logs) and not any(x["status"]=="FAILURE_MARKER" for x in logs):
                    row["status"]="HISTORICAL_SET_MATCH_REVIEW" if row["manifest_match"] else "HISTORICAL_SET_DIFFERENCE_REVIEW"
            except (FileNotFoundError,ValueError) as exc:
                row["master_read_error"]=str(exc)
            rows.append(row)
            print("VP05_LEGACY_BOUNDARY",json.dumps(row,ensure_ascii=False),flush=True)
        r.check_pins(pins)
        dest=c.AUDIT_DIR/f"three_loop_stage5_vp05_legacy_boundary_{time.time_ns()}.json"
        with dest.open("x",encoding="utf-8") as f:
            json.dump({"status":"VP05_LEGACY_BOUNDARY_REVIEW_NOT_CLOSURE","preflight_sha256":SHA,"family":F,"rows":rows,"evidence":pins,"full_closure_proven":False,"kira_executed":False},f,indent=2,ensure_ascii=False)
        print("VP05_LEGACY_BOUNDARY_REPORT",dest,flush=True)
if __name__=="__main__":main()
