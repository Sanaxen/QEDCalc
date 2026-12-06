"""Stage5 VP05 full d-boundary trial; retain historical projects and evidence."""
import json,shutil,subprocess,sys,time
from pathlib import Path
from examples import three_loop_stage5_vp05_legacy_boundary as l
c,cc,api,v,r,F=l.c,l.cc,l.api,l.v,l.r,l.F
REPORT="three_loop_stage5_vp05_legacy_boundary_1796594216507607000.json"
SHA="b636e369a263da6109917fc4dc5e7fe12f8b535ac3d4b201d707be8a37751b73"
SEED="r8s5d3"
def input_scope(project):
    return {p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}
def main():
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={F},"Registry/ledger scope")
        report=c.AUDIT_DIR/REPORT
        v.require(v.digest(report)==SHA,"Legacy report changed")
        d=v.load(report)
        v.require(d["status"]=="VP05_LEGACY_BOUNDARY_REVIEW_NOT_CLOSURE" and d["preflight_sha256"]==l.SHA and len(d["evidence"])==314,"Legacy report scope")
        pins=d["evidence"];r.check_pins(pins)
        pre=c.AUDIT_DIR/l.REPORT
        v.require(v.digest(pre)==l.SHA,"Preflight changed")
        p=v.load(pre)
        v.require(v.digest(c.DEFERRED_PATH)==p["ledger_sha256"],"Ledger changed")
        candidate=p["candidate_masters"]
        v.require(len(candidate)==len(set(candidate))==63,"Candidate scope")
        rows={x["seed"]:x for x in d["rows"]}
        v.require(rows["r9s5d2"]["manifest_match"] and rows["r9s5d2"]["status"]=="HISTORICAL_SET_MATCH_REVIEW" and rows[SEED]["logs"]==[] and rows[SEED]["status"]=="HISTORICAL_COMPLETION_UNVERIFIED","Boundary scope")
        output=c.ROOT/"output"
        original=r.plain(Path(rows[SEED]["project"]),output)
        v.require(original==cc._project(F,"masters",cc._parse_seed(p["baseline"]),cc._parse_seed(SEED)).resolve(),"Source project")
        v.require(set(cc._read_integrals(original/cc.MANDATORY_NAME,F))==set(candidate),"Mandatory scope")
        v.require(not (original/"standard_guard_running.lock").exists(),"Source lock")
        proc=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
        v.require(proc.returncode==1 and not proc.stdout.strip() and not proc.stderr.strip(),"Kira process check")
        project=output/"kira_vp05_full_stage5_d_trial_r8s5d3"
        inputs={f:v.digest(r.plain(original/f,original)) for f in r.INPUTS}
        v.require(all(pins.get(str(original/f))==inputs[f] for f in r.INPUTS[:-1]),"Source inputs not pinned")
        if not project.exists():
            v.require(shutil.disk_usage(output).free>=r.FLOOR,"Disk reserve")
            temp=project.with_name(project.name+"_prepare")
            v.require(not temp.exists(),"Incomplete preparation")
            temp.mkdir()
            for f in r.INPUTS:
                target=temp/f;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(original/f,target)
            r.verify_inputs(temp,inputs);temp.rename(project)
        r.plain(project,output);r.verify_inputs(project,inputs)
        v.require(not (project/"standard_guard_running.lock").exists(),"Active guard")
        receipt=project/"standard_guard_exit.json"
        if not r.completed(project):
            v.require(not receipt.exists() and input_scope(project)==set(r.INPUTS),"Existing incomplete trial; preserve and review")
            v.require(shutil.disk_usage(output).free>=r.FLOOR,"Disk reserve")
            print("VP05_D_TRIAL_RUN",str(project),flush=True)
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch","--project",str(project),"--log","kira_vp05_stage5_d_trial.log"],cwd=c.ROOT).returncode
            if code!=0 or not r.completed(project):
                print("VP05_D_TRIAL_STOP",code,str(receipt),flush=True)
                return 2
        r.verify_inputs(project,inputs);r.check_pins(pins)
        path,actual=api.find_master_list(project,F)
        r.plain(path,project)
        result=l.compare(candidate,actual,p["legacy_candidate_masters"])
        payload={"status":"VP05_D_TRIAL_SET_MATCH" if result["manifest_match"] else "VP05_D_TRIAL_SET_DIFFERENCE","family":F,"seed":SEED,"parent_sha256":SHA,"project":str(project),"inputs":inputs,"master_source":str(path),"master_sha256":v.digest(path),"guard_sha256":v.digest(receipt),"actual_masters":actual,**result,"full_closure_proven":False}
        dest=c.AUDIT_DIR/f"three_loop_stage5_vp05_d_trial_{time.time_ns()}.json"
        with dest.open("x",encoding="utf-8") as f:json.dump(payload,f,indent=2,ensure_ascii=False)
        print("VP05_D_TRIAL_RESULT",json.dumps(payload,ensure_ascii=False),flush=True)
        print("VP05_D_TRIAL_REPORT",dest,flush=True)
        return 0 if result["manifest_match"] else 2
if __name__=="__main__":raise SystemExit(main())
