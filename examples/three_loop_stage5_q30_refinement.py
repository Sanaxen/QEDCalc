"""Q30 pinned strict-subset refinement; preserve parent, resume completed jobs."""
import json, os, shutil, subprocess, sys
from argparse import Namespace
from pathlib import Path
from examples import three_loop_stage5_recovery_run as r
from examples import three_loop_stage4_promotion_review as v
from examples import three_loop_stage5_q23_registration as reg
from examples import three_loop_stage5_q30_expanded as ex
from three_loop.master_basis_batch import atomic_json

c,cc,api=r.c,r.cc,r.api
F="Q30_full"
BASE="r9s3d0"
OLD="r10s4d1"
NEW="r10s4d2"
PARENT_SHA="89feeee4fad1f500383245cc899b846ee7f270c5136d455242ad694d7adda663"

def subset(candidate,actual):
    v.require(len(candidate)==64 and len(actual)==63 and actual<candidate,"Not exact strict subset")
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
        diagnostic=c.AUDIT_DIR/ex.REPORT
        v.require(v.digest(diagnostic)==ex.SHA,"Original diagnostic changed")
        d=v.load(diagnostic)
        v.require(v.digest(c.DEFERRED_PATH)==d["ledger_sha256"],"Ledger changed")
        r.check_pins(d["evidence"])
        pins=dict(d["evidence"])
        base=cc._parse_seed(BASE);old=cc._parse_seed(OLD);new=cc._parse_seed(NEW)
        stem=cc._stem(F,"masters",base,old)
        parent=c.AUDIT_DIR/(stem+"_audit.json")
        v.require(v.digest(parent)==PARENT_SHA,"Parent proof changed")
        a=v.load(parent);m=v.load(c.AUDIT_DIR/(stem+"_manifest.json"))
        candidate=set(m["candidate_masters"]);targets=m["closure_targets"]
        v.require(a["family"]==F and a["candidate_master_count"]==64 and len(targets)==82 and
                  len(set(targets))==82 and a["closure_mode"]=="union-plus-candidate","Parent scope")
        v.require(len(a["boundary_rows"])==3 and {x["seed"] for x in a["boundary_rows"]}=={s.tag for s in old.one_axis_extensions()},"Parent boundary scope")
        union=Path(a["union_reduction_audit"]);u=v.load(union)
        v.require(u["family"]==F and u["required_envelope"]==OLD and u["parent_diagnostic_sha256"]==ex.SHA and u["audit_pass"] is True,"Expanded union identity")
        source_targets=Path(a["source_union_target_file"])
        v.require(cc._read_integrals(source_targets,F)==ex.expanded(d)==targets,"Expanded union scope")
        union_project=Path(u["project"])
        v.require(r.completed(union_project) and v.digest(union_project/"standard_guard_exit.json")==u["guard_receipt_sha256"],"Union receipt")
        v.require(cc._read_integrals(union_project/ex.ur.MANDATORY_NAME,F)==targets,"Union mandatory mismatch")
        mp,mm,_=api.find_or_infer_masters(union_project,F,mandatory_targets=targets)
        v.require(set(mm)==candidate==set(u["candidate_masters"]) and set(cc._read_integrals(Path(a["candidate_master_file"]),F))==candidate,"Union candidate mismatch")
        v.require(Path(u["masters_final"]).resolve()==mp.resolve(),"Union master source")
        projects=[Path(b["project"]) for b in a["boundary_rows"]]
        evidence={str(p):v.digest(p) for p in (parent,union,source_targets,mp,Path(a["candidate_master_file"]),cc._manifest_path(F,"masters",base,old),union_project/"standard_guard_exit.json",union_project/ex.ur.MANDATORY_NAME)}

        refined=None
        for b in a["boundary_rows"]:
            project=Path(b["project"])
            seed=cc._parse_seed(b["seed"])
            v.require(project==cc._project(F,"masters",base,seed),"Parent project mismatch")
            sectors=cc._target_sectors(targets);top=cc._maximal_sectors([api.build_family_spec(F).top_sector,*sectors])
            spec=api.build_family_spec(F)
            v.require((project/"jobs.yaml").read_text(encoding="utf-8")==api.render_jobs_yaml(spec,seed,solver="masters",mandatory_file=cc.MANDATORY_NAME,reduce_sectors=sectors),"Parent jobs mismatch")
            v.require((project/"config/integralfamilies.yaml").read_text(encoding="utf-8")==api.render_integralfamilies_yaml(spec,top_level_sectors=top),"Parent family config mismatch")
            v.require((project/"config/kinematics.yaml").read_text(encoding="utf-8")==api.render_kinematics_yaml(),"Parent kinematics mismatch")
            for f in ("jobs.yaml","config/integralfamilies.yaml","config/kinematics.yaml"):evidence[str(project/f)]=v.digest(project/f)

            v.require(r.completed(project) and cc._read_integrals(project/cc.MANDATORY_NAME,F)==targets,"Parent completion/input")
            path,masters,mode=api.find_or_infer_masters(project,F,mandatory_targets=targets)
            actual=set(masters);x=next(x for x in a["boundary_rows"] if x["seed"]==b["seed"])
            v.require(Path(x["project"]).resolve()==project and Path(x["masters_final"]).resolve()==path.resolve() and
                      x["master_count"]==len(actual) and set(x["missing_candidate_masters"])==candidate-actual and
                      set(x["new_masters"])==actual-candidate,"Parent audit mismatch")
            for f in (path,project/"standard_guard_exit.json",project/cc.MANDATORY_NAME):evidence[str(f)]=v.digest(f)
            if b["seed"]==NEW:
                v.require(x["refinement_candidate"] is True,"Missing refinement flag")
                refined=subset(candidate,actual);source=path;source_mode=mode
            else:v.require(actual==candidate and x["stable"] is True,"Unexpected parent boundary")
        v.require(refined is not None and candidate-set(refined)=={"Q30_full[1,1,1,1,0,-1,1,1,1,0,0,0]"},"Unexpected removed master")
        proof=c.AUDIT_DIR/f"three_loop_q30_full_masters_{BASE}_union_{NEW}_refinement_reduction_audit.json"
        copy=c.AUDIT_DIR/f"q30_full_masters_{BASE}_union_{NEW}_refined_masters.txt"
        text="\n".join(refined)+"\n"
        if copy.exists():v.require(copy.read_text(encoding="utf-8")==text,"Refined copy changed")
        else:
            with copy.open("x",encoding="utf-8",newline="\n") as f:f.write(text)
        payload={"schema_version":1,"stage":"master_basis_candidate_refinement","family":F,"baseline_seed":BASE,"solver":"masters",
                 "source_target_file":a["source_union_target_file"],"mandatory_target_count":a["union_target_count"],
                 "required_envelope":NEW,"candidate_master_count":63,"candidate_masters":refined,"candidate_master_copy":str(copy),
                 "refined_from_closure_audit":str(parent),"refined_from_boundary_seed":NEW,"refined_from_master_source":str(source),
                 "master_source_mode":source_mode,"audit_pass":True}
        write_once(proof,payload)
        write_once(c.AUDIT_DIR/"three_loop_q30_stage5_refinement_parent_pins.json",{"evidence":evidence,"original_pins":pins,"removed":sorted(candidate-set(refined))})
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
        manifest={"schema_version":1,"stage":"master_basis_candidate_closure","family":F,"representative":spec.representative,"diagrams":list(spec.diagrams),"baseline_seed":BASE,"solver":"masters","union_reduction_audit":str(proof),"source_union_target_file":str(resolved[4]),"union_target_count":len(resolved[5]),"candidate_envelope":NEW,"candidate_master_file":str(copy),"candidate_master_count":63,"candidate_masters":refined,"closure_mode":"refined-candidate-only","closure_target_count":63,"closure_targets":refined,"reduce_sectors":sectors,"top_level_mode":"refined-candidate-maximal-sectors","top_level_sectors":top,"boundaries":boundary_projects}
        write_once(cc._manifest_path(F,"masters",base,new),manifest)
        for b in boundary_projects:
            project=Path(b["project"])
            if r.completed(project):
                print("Q30_REUSE",b["seed"],flush=True);continue
            v.require({p.relative_to(project) for p in project.rglob("*") if p.is_file()}=={Path(f) for f in r.INPUTS},"Unexpected runtime; preserve and review")
            v.require(shutil.disk_usage(output).free>=r.FLOOR,"Disk reserve")
            print("Q30_RUN",b["seed"],flush=True)
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch","--project",str(project),"--log","kira_masters_candidate_closure.log"],cwd=c.ROOT).returncode
            v.require(code==0 and r.completed(project),"Guarded refinement stopped")
        r.check_pins(evidence)
        r.check_pins(pins)
        audit=c.AUDIT_DIR/(cc._stem(F,"masters",base,new)+"_audit.json")
        if not audit.exists():
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_candidate_closure","--family",F,"--baseline-seed",BASE,"--solver","masters","--finalize"],cwd=c.ROOT).returncode
            v.require(code in (0,1) and audit.exists(),"Finalize failed")

        checked=v.load(audit)
        if not (checked["audit_pass"] and checked["stable_under_one_axis_extensions"]):
            print("Q30_REFINEMENT_CLOSURE_REVIEW",audit,flush=True)
            return 2

        ready=c._promotion_ready_path(F)
        if not ready.exists():c._record_promotion_ready(F,BASE,basis_count=63,basis_source=str(copy),proof_mode="masters-initiate-union-plus-iterative-one-axis-closure",proof_audit=str(audit))
        verified=v.verify_ready(F,ready)
        v.require(verified["basis_id"]=="Q30_final63","Ready ID mismatch")
        write_once(c.AUDIT_DIR/"three_loop_q30_stage5_refinement_review.json",{"status":"READY_EVIDENCE_MATCH","family":F,**verified})
        print("Q30_REFINEMENT_READY Q30_final63",flush=True)

if __name__=="__main__":raise SystemExit(main())
