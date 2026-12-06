"""Read-only Stage5 VP05 gap snapshot; no solver, registry or ledger mutation."""
import json,time,shutil
from collections import Counter
from pathlib import Path
from examples import three_loop_stage5_lbl02_registration as reg
from examples import three_loop_stage5_recovery_run as r
from examples import three_loop_vp05_stage2_boundary_recovery as old
from examples import three_loop_stage4_promotion_review as v
c,cc,api=r.c,r.cc,r.api
F="VP05_full"
SOURCE=old.ROOT/"report_1795766922672670100.json"
SHA="c61fe4a04509aa107aa8a111edc39f0e181f3066c3b917f03f992946ac782553"
EXPECTED={"r9s5d2":set(),"r8s6d2":{202,203,204,205,206,207,228,229,230,231,234,237,238,239},"r8s5d3":{202,203,206,207,234,238,239}}

def summarize(rows):
    v.require(len(rows)==78,"Expected 78 obligations")
    result={}
    for seed,missing in EXPECTED.items():
        subset=[x for x in rows if x["seed"]==seed]
        v.require(len(subset)==26 and len({x["sector"] for x in subset})==26,"Sector scope")
        v.require(all(x["full_seed_closure_proven"] is False and type(x["local_evidence_present"]) is bool for x in subset),"Local evidence scope")
        gaps={x["sector"] for x in subset if not x["local_evidence_present"]}
        v.require(gaps==missing,"Historical gap changed")
        result[seed]={"local_evidence":26-len(gaps),"missing":sorted(gaps)}
    return result

def candidate_scope(candidates,manifest,targets):
    # Master membership is independent of list serialization order.
    a,b,t=set(candidates),set(manifest),set(targets)
    info={"file_count":len(candidates),"manifest_count":len(manifest),
          "target_count":len(targets),"same_order":candidates==manifest,
          "file_only":sorted(a-b),"manifest_only":sorted(b-a),
          "candidate_not_target":sorted(a-t),"target_not_candidate":sorted(t-a)}
    print("VP05_CANDIDATE_SCOPE",json.dumps(info,ensure_ascii=False),flush=True)
    v.require(len(candidates)==len(a)==len(manifest)==len(b)==63,"Candidate count or duplicate")
    v.require(a==b,"Candidate membership mismatch")
    v.require(len(t)==len(targets) and a==t,"Candidate-only target membership mismatch")
    return info

def main():
    with c._controller_lock():
        c._cache_registry_once()
        ledger=c._load_deferred()
        v.require(set(c.execution_families())==set(ledger["active"])==reg.AFTER=={F},"Registry/ledger scope")
        v.require(not c._promotion_ready_path(F).exists(),"Unexpected promotion ready")
        v.require(v.digest(SOURCE)==SHA,"Historical report changed")
        prior=v.load(SOURCE)
        v.require(prior["status"]=="VP05_BOUNDARY_RECOVERY_NOT_CLOSURE" and prior["full_closure_proven"] is False,"Historical report scope")
        pins=dict(prior["inputs"])
        r.check_pins(pins)
        counts=summarize(prior["boundaries"])
        v.require(prior["local_evidence_total"]==57,"Historical total")
        gap=old.gap
        manifest=gap.AUDIT/f"{gap.PREFIX}_candidate_{gap.CANDIDATE_SEED}_closure_manifest.json"
        v.require(str(manifest) in pins,"Manifest not pinned")
        m=v.load(manifest)
        candidates=cc._read_integrals(Path(m["candidate_master_file"]),F)
        scope=candidate_scope(candidates,m["candidate_masters"],m["closure_targets"])
        base=cc._parse_seed(m["baseline_seed"]);env=cc._parse_seed(m["candidate_envelope"])
        v.require({x.tag for x in env.one_axis_extensions()}==set(EXPECTED),"Seed scope")
        standard=[]
        for seed in env.one_axis_extensions():
            project=cc._project(F,"masters",base,seed)
            entry={"seed":seed.tag,"project":str(project),"exists":project.is_dir(),"state":"MISSING_PROJECT"}
            if project.is_dir():
                v.require(not (project/"standard_guard_running.lock").exists(),"Active guard lock")
                mandatory=project/cc.MANDATORY_NAME
                entry["mandatory_match"]=mandatory.is_file() and cc._read_integrals(mandatory,F)==m["closure_targets"]
                receipt=project/"standard_guard_exit.json"
                entry["receipt"]=v.load(receipt) if receipt.is_file() else None
                entry["state"]="UNVERIFIED_COMPLETION"
                if entry["mandatory_match"] and r.completed(project):
                    path,masters,mode=api.find_or_infer_masters(project,F,mandatory_targets=m["closure_targets"])
                    entry.update(state="COMPLETED",master_count=len(set(masters)),missing=sorted(set(candidates)-set(masters)),extra=sorted(set(masters)-set(candidates)),master_source=str(path))
                    pins[str(path)]=v.digest(path)
                for p in (mandatory,receipt,project/"jobs.yaml",project/"config/integralfamilies.yaml",project/"config/kinematics.yaml"):
                    if p.is_file():pins[str(p)]=v.digest(p)
            standard.append(entry)
        # Prior local retention remains historical evidence, not a current solver replay.
        r.check_pins(pins)
        dest=c.AUDIT_DIR/f"three_loop_stage5_vp05_preflight_{time.time_ns()}.json"
        payload={"schema_version":1,"status":"VP05_STAGE5_PREFLIGHT_NOT_CLOSURE","family":F,"ledger_sha256":v.digest(c.DEFERRED_PATH),"historical_report_sha256":SHA,"candidate_count":63,"candidate_scope":scope,"candidate_masters":candidates,"baseline":base.tag,"envelope":env.tag,"historical_local_counts":counts,"historical_local_total":57,"standard_boundaries":standard,"free_bytes":shutil.disk_usage(c.ROOT/"output").free,"evidence":pins,"full_closure_proven":False,"kira_executed":False}
        with dest.open("x",encoding="utf-8") as f:json.dump(payload,f,indent=2,ensure_ascii=False)
        print("VP05_STAGE5_PREFLIGHT",json.dumps({k:val for k,val in payload.items() if k not in ("evidence","candidate_masters")},ensure_ascii=False),flush=True)
        print("VP05_STAGE5_PREFLIGHT_REPORT",dest,flush=True)
if __name__=="__main__":main()

