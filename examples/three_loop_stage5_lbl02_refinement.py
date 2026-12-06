"""LBL02 pinned strict-subset refinement; preserve parent, resume completed jobs."""
import json, os, shutil, subprocess, sys
from argparse import Namespace
from pathlib import Path
from examples import three_loop_stage5_recovery_run as r
from examples import three_loop_stage4_promotion_review as v
from examples import three_loop_stage5_q30_registration as reg
from three_loop.master_basis_batch import atomic_json

c,cc,api=r.c,r.cc,r.api
F="LBL02_full"
BASE="r9s3d0"
OLD="r9s4d2"
NEW="r10s4d2"
REPORT="three_loop_stage5_lbl02_preflight_1796539847027851200.json"
REPORT_SHA="9e6353705ed86705b01781a536faa1f446057497a5249ce099bbba605dcaab2e"

def subset(candidate,actual):
    v.require(len(candidate)==206 and len(actual)==204 and actual<candidate,"Not exact strict subset")
    return sorted(actual)

def write_once(path,data):
    if path.exists():
        v.require(v.load(path)==data,"Existing artifact differs: "+str(path))
    else:
        with path.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2)

def main():
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==reg.AFTER and set(c._load_deferred()["active"])==reg.AFTER,"Registry/ledger scope")
        output=(c.ROOT/"output").resolve()
        v.require(shutil.disk_usage(output).free>=r.FLOOR,"Disk reserve")
        p=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
        v.require(p.returncode==1 and not p.stdout.strip(),"Kira active or check failed")
        report=c.AUDIT_DIR/REPORT
        v.require(v.digest(report)==REPORT_SHA,"Preflight changed")
        d=v.load(report)
        v.require(d["status"]=="READ_ONLY_NOT_RELEASE" and v.digest(c.DEFERRED_PATH)==d["ledger_sha256"],"Ledger/report scope")
        v.require(len(d["families"])==1,"Family scope")
        row=d["families"][0]
        v.require(row["family"]==F and row["status"]=="RECOVERY_PLAN_REVIEW" and row["baseline"]==BASE and row["envelope"]==OLD,"Preflight identity")
        pins={x["path"]:x["sha256"] for x in row["evidence"]}
        r.check_pins(pins)
        base=cc._parse_seed(BASE);old=cc._parse_seed(OLD);new=cc._parse_seed(NEW)
        stem=cc._stem(F,"masters",base,old)
        manifest=c.AUDIT_DIR/(stem+"_manifest.json")
        m=v.load(manifest)
        candidate=set(m["candidate_masters"]);targets=m["closure_targets"]
        v.require(m["family"]==F and m["baseline_seed"]==BASE and m["candidate_envelope"]==OLD and m["closure_mode"]=="union-plus-candidate" and len(candidate)==206 and candidate==set(row["candidate_masters"]) and targets==row["closure_targets"] and len(set(targets))==1089,"Parent manifest mismatch")
        union=Path(m["union_reduction_audit"]);u=v.load(union)
        v.require(u["audit_pass"] is True and u["family"]==F and u["required_envelope"]==OLD and set(u["candidate_masters"])==candidate and cc._read_integrals(Path(m["source_union_target_file"]),F)==targets,"Parent union mismatch")
        v.require({b["seed"]:b["state"] for b in row["boundaries"]}=={NEW:"COMPLETED","r9s5d2":"HISTORICAL_TIME_STOP","r9s4d3":"PREPARED_ONLY"},"Unexpected parent state")
        b=next(b for b in row["boundaries"] if b["seed"]==NEW)
        project=cc._project(F,"masters",base,new)
        v.require(Path(b["project"]).resolve()==project.resolve() and r.completed(project) and cc._read_integrals(project/cc.MANDATORY_NAME,F)==targets,"Parent completed scope")
        source,masters,source_mode=api.find_or_infer_masters(project,F,mandatory_targets=targets)
        refined=subset(candidate,set(masters))
        removed=sorted(candidate-set(refined))
        v.require(removed==sorted(b["missing_candidate"]) and not b["new_masters"] and removed==sorted(["LBL02_full[1,1,1,1,1,1,0,1,1,-1,0,0]","LBL02_full[1,1,1,1,1,1,1,1,1,-4,0,0]"]),"Unexpected removed masters")
        projects=[Path(b["project"]) for b in row["boundaries"]]
        # A separate partial parent audit is not a passing aggregate closure.
        parent=c.AUDIT_DIR/"three_loop_lbl02_stage5_partial_refinement_parent.json"
        a={"schema_version":1,"family":F,"baseline_seed":BASE,"solver":"masters","candidate_envelope":OLD,
           "candidate_master_count":206,"source_union_target_file":m["source_union_target_file"],
           "union_target_count":m["union_target_count"],"closure_target_count":1089,
           "boundary_rows":[{"seed":NEW,"project":str(project),"masters_final":str(source),"master_count":204,
           "missing_candidate_masters":removed,"new_masters":[],"refinement_candidate":True,"stable":False,
           "completion_verified":True},{"seed":"r9s5d2","state":"HISTORICAL_TIME_STOP"},{"seed":"r9s4d3","state":"PREPARED_ONLY"}],
           "audit_pass":False,"stable_under_one_axis_extensions":False,"status":"PARTIAL_PARENT_NOT_CLOSURE_PROOF",
           "preflight_sha256":REPORT_SHA}
        write_once(parent,a)
        evidence={str(parent):v.digest(parent),str(report):REPORT_SHA,**pins}
        proof=c.AUDIT_DIR/f"three_loop_lbl02_full_masters_{BASE}_union_{NEW}_refinement_reduction_audit.json"
        copy=c.AUDIT_DIR/f"lbl02_full_masters_{BASE}_union_{NEW}_refined_masters.txt"
        text="\n".join(refined)+"\n"
        if copy.exists():v.require(copy.read_text(encoding="utf-8")==text,"Refined copy changed")
        else:
            with copy.open("x",encoding="utf-8",newline="\n") as f:f.write(text)
        payload={"schema_version":1,"stage":"master_basis_candidate_refinement","family":F,"baseline_seed":BASE,"solver":"masters",
                 "source_target_file":a["source_union_target_file"],"mandatory_target_count":a["union_target_count"],
                 "required_envelope":NEW,"candidate_master_count":204,"candidate_masters":refined,"candidate_master_copy":str(copy),
                 "refined_from_closure_audit":str(parent),"refined_from_boundary_seed":NEW,"refined_from_master_source":str(source),
                 "master_source_mode":source_mode,"audit_pass":True}
        write_once(proof,payload)
        write_once(c.AUDIT_DIR/"three_loop_lbl02_stage5_refinement_parent_pins.json",{"evidence":evidence,"original_pins":pins,"removed":sorted(candidate-set(refined))})
        args=Namespace(family=F,baseline_seed=base,solver="masters")
        resolved=cc._resolve(args)
        v.require(resolved[2]==proof and resolved[8]==refined and resolved[9]=="refined-candidate-only","Resolver mismatch")
        spec=resolved[0];sectors=cc._target_sectors(refined);top=cc._maximal_sectors(sectors)
        boundary_projects=[]
        for seed in new.one_axis_extensions():
            project=cc._project(F,"masters",base,seed)
            v.require(project not in projects,"Parent path collision")
            boundary_projects.append({"seed":seed.tag,"project":str(project),"mandatory_file":str(project/cc.MANDATORY_NAME),"reused_master_result":False,"reuse_note":""})
            if not project.exists():
                api.export_kira_project(spec,project,seed=seed,solver="masters",mandatory_file=cc.MANDATORY_NAME,reduce_sectors=sectors,top_level_sectors=top,clean=False)
                (project/cc.MANDATORY_NAME).write_text(text,encoding="utf-8",newline="\n")
            v.require(cc._read_integrals(project/cc.MANDATORY_NAME,F)==refined,"Refined mandatory mismatch")
            v.require((project/"jobs.yaml").read_text(encoding="utf-8")==api.render_jobs_yaml(spec,seed,solver="masters",mandatory_file=cc.MANDATORY_NAME,reduce_sectors=sectors),"Jobs changed")
            v.require((project/"config/integralfamilies.yaml").read_text(encoding="utf-8")==api.render_integralfamilies_yaml(spec,top_level_sectors=top),"Family config changed")
            v.require((project/"config/kinematics.yaml").read_text(encoding="utf-8")==api.render_kinematics_yaml(),"Kinematics changed")
            v.require(not (project/"standard_guard_running.lock").exists(),"Active lock")
        manifest={"schema_version":1,"stage":"master_basis_candidate_closure","family":F,"representative":spec.representative,"diagrams":list(spec.diagrams),"baseline_seed":BASE,"solver":"masters","union_reduction_audit":str(proof),"source_union_target_file":str(resolved[4]),"union_target_count":len(resolved[5]),"candidate_envelope":NEW,"candidate_master_file":str(copy),"candidate_master_count":204,"candidate_masters":refined,"closure_mode":"refined-candidate-only","closure_target_count":204,"closure_targets":refined,"reduce_sectors":sectors,"top_level_mode":"refined-candidate-maximal-sectors","top_level_sectors":top,"boundaries":boundary_projects}
        write_once(cc._manifest_path(F,"masters",base,new),manifest)
        for b in boundary_projects:
            project=Path(b["project"])
            if r.completed(project):
                print("LBL02_REUSE",b["seed"],flush=True);continue
            v.require({p.relative_to(project) for p in project.rglob("*") if p.is_file()}=={Path(f) for f in r.INPUTS},"Unexpected runtime; preserve and review")
            v.require(shutil.disk_usage(output).free>=r.FLOOR,"Disk reserve")
            print("LBL02_RUN",b["seed"],flush=True)
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch","--project",str(project),"--log","kira_masters_candidate_closure.log"],cwd=c.ROOT).returncode
            v.require(code==0 and r.completed(project),"Guarded refinement stopped")
        r.check_pins(evidence)
        audit=c.AUDIT_DIR/(cc._stem(F,"masters",base,new)+"_audit.json")
        if not audit.exists():
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_candidate_closure","--family",F,"--baseline-seed",BASE,"--solver","masters","--finalize"],cwd=c.ROOT).returncode
            v.require(code in (0,1) and audit.exists(),"Finalize failed")
        checked=v.load(audit)
        if not (checked["audit_pass"] and checked["stable_under_one_axis_extensions"]):
            print("LBL02_REFINEMENT_CLOSURE_REVIEW",audit,flush=True)
            return 2
        ready=c._promotion_ready_path(F)
        if not ready.exists():c._record_promotion_ready(F,BASE,basis_count=204,basis_source=str(copy),proof_mode="masters-initiate-union-plus-iterative-one-axis-closure",proof_audit=str(audit))
        verified=v.verify_ready(F,ready)
        v.require(verified["basis_id"]=="LBL02_final204","Ready ID mismatch")
        write_once(c.AUDIT_DIR/"three_loop_lbl02_stage5_refinement_review.json",{"status":"READY_EVIDENCE_MATCH","family":F,**verified})
        print("LBL02_REFINEMENT_READY LBL02_final204",flush=True)

if __name__=="__main__":raise SystemExit(main())
