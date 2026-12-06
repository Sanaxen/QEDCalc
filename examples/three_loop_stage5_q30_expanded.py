"""Q30 expanded union: preserve old evidence; guarded common-envelope and closure."""
import hashlib,json,shutil,subprocess,sys
from argparse import Namespace
from pathlib import Path
from examples import three_loop_stage5_recovery_run as r
from examples import three_loop_stage4_promotion_review as v
from examples import three_loop_stage5_q23_registration as reg
from examples import three_loop_master_basis_union_reduction as ur
from examples.three_loop_stage5_q23_refinement import write_once
c,cc,api=r.c,r.cc,r.api
F="Q30_full"
REPORT="three_loop_q30_stage5_diagnostic_1796534572018488500.json"
SHA="34632a0cd7edfe2fe1ee3850badc318cec5e0c8bb777a69302003fdb80602268"
BASE="r9s3d0"
ENV="r10s4d1"

def expanded(d):
    old=set(d["candidate_masters"])
    rows=d["boundaries"]
    v.require(len(old)==81 and len(rows)==3 and all(x["state"]=="COMPLETED" and x["saved_audit_matches"] for x in rows),"Parent scope")
    sets=[]
    for x in rows:
        missing=set(x["missing"]);extra=set(x["extra"])
        v.require(missing<=old and not extra&old,"Invalid difference")
        actual=(old-missing)|extra
        v.require(len(actual)==x["master_count"],"Count mismatch")
        sets.append(actual)
    union=set.union(*sets)
    v.require(len(union)==82 and old<=union and union==set(d["boundary_union"]) and len(set.intersection(*sets))==63,"Union mismatch")
    return sorted(union)

def write_targets(path,targets):
    payload="\n".join(targets)+"\n"
    if path.exists():v.require(path.read_text(encoding="utf-8")==payload,"Target changed")
    else:
        with path.open("x",encoding="utf-8",newline="\n") as f:f.write(payload)

def run_project(spec,project,seed,targets,mandatory):
    sectors=cc._target_sectors(targets)
    top=cc._maximal_sectors([spec.top_sector,*sectors])
    if not project.exists():
        api.export_kira_project(spec,project,seed=seed,solver="masters",mandatory_file=mandatory,
             reduce_sectors=sectors,top_level_sectors=top,clean=False)
        write_targets(project/mandatory,targets)
    v.require(cc._read_integrals(project/mandatory,F)==targets,"Mandatory mismatch")
    v.require((project/"jobs.yaml").read_text(encoding="utf-8")==api.render_jobs_yaml(spec,seed,solver="masters",mandatory_file=mandatory,reduce_sectors=sectors),"Jobs changed")
    v.require((project/"config/integralfamilies.yaml").read_text(encoding="utf-8")==api.render_integralfamilies_yaml(spec,top_level_sectors=top),"Family config changed")
    v.require((project/"config/kinematics.yaml").read_text(encoding="utf-8")==api.render_kinematics_yaml(),"Kinematics changed")
    v.require(not (project/"standard_guard_running.lock").exists(),"Active guard lock")
    if not r.completed(project):
        expected={Path(x) for x in r.INPUTS if x!=cc.MANDATORY_NAME}|{Path(mandatory)}
        v.require({p.relative_to(project) for p in project.rglob("*") if p.is_file()}==expected,"Unexpected runtime; preserve and review")
        v.require(shutil.disk_usage(project).free>=r.FLOOR,"Disk reserve")
        print("Q30_RUN",seed.tag,flush=True)
        code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch","--project",str(project),"--log","kira_q30_expanded.log"],cwd=c.ROOT).returncode
        v.require(code==0 and r.completed(project),"Guard stopped")
    else:print("Q30_REUSE",seed.tag,flush=True)
    return api.find_or_infer_masters(project,F,mandatory_targets=targets)

def main():
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==reg.AFTER and set(c._load_deferred()["active"])==reg.AFTER,"Registry scope")
        report=c.AUDIT_DIR/REPORT
        v.require(v.digest(report)==SHA,"Diagnostic changed")
        d=v.load(report)
        v.require(d["family"]==F and d["baseline"]==BASE and d["envelope"]==BASE and d["decision"]=="EXTRA_MASTER_UNION_OR_SCOPE_REVIEW","Diagnostic identity")
        v.require(v.digest(c.DEFERRED_PATH)==d["ledger_sha256"],"Ledger changed")
        r.check_pins(d["evidence"])
        targets=expanded(d)
        p=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
        v.require(p.returncode==1 and not p.stdout.strip(),"Kira active or check failed")
        spec=api.build_family_spec(F);base=cc._parse_seed(BASE);env=cc._parse_seed(ENV)
        v.require(api.required_envelope(targets,floor=env)==env,"Envelope insufficient")
        source=c.AUDIT_DIR/"q30_full_stage5_expanded_union82.txt"
        write_targets(source,targets)
        project=c.ROOT/"output"/"kira_q30_full_stage5_expanded_union_r10s4d1"
        path,masters,mode=run_project(spec,project,env,targets,ur.MANDATORY_NAME)
        candidate=sorted(set(masters))
        v.require(bool(candidate),"Empty candidate")
        copy=c.AUDIT_DIR/f"q30_full_masters_{BASE}_union_{ENV}_masters.txt"
        write_targets(copy,candidate)
        union=c.AUDIT_DIR/f"three_loop_q30_full_masters_{BASE}_union_{ENV}_reduction_audit.json"
        payload={"schema_version":1,"family":F,"baseline_seed":BASE,"solver":"masters","source_target_file":str(source),
             "mandatory_target_count":82,"mandatory_target_sha256":ur._sha256_targets(targets),"required_envelope":ENV,
             "project":str(project),"masters_final":str(path),"master_source_mode":mode,"candidate_master_count":len(candidate),
             "candidate_masters":candidate,"candidate_master_copy":str(copy),"audit_pass":True,
             "parent_diagnostic_sha256":SHA,"guard_receipt_sha256":v.digest(project/"standard_guard_exit.json")}
        write_once(union,payload)
        print("Q30_EXPANDED_CANDIDATE",len(candidate),"new_vs_union",len(set(candidate)-set(targets)),flush=True)
        args=Namespace(family=F,baseline_seed=base,solver="masters")
        resolved=cc._resolve(args)
        v.require(resolved[2]==union and resolved[3]==env and resolved[7]==candidate,"Resolver mismatch")
        closure=resolved[8]
        sectors=cc._target_sectors(closure);top=cc._maximal_sectors([spec.top_sector,*sectors])
        boundaries=[{"seed":s.tag,"project":str(cc._project(F,"masters",base,s)),
                     "mandatory_file":str(cc._project(F,"masters",base,s)/cc.MANDATORY_NAME),
                     "reused_master_result":False,"reuse_note":""} for s in env.one_axis_extensions()]
        manifest={"schema_version":1,"stage":"master_basis_candidate_closure","family":F,"representative":spec.representative,
                 "diagrams":list(spec.diagrams),"baseline_seed":BASE,"solver":"masters","union_reduction_audit":str(union),
                 "source_union_target_file":str(source),"union_target_count":82,"candidate_envelope":ENV,
                 "candidate_master_file":str(copy),"candidate_master_count":len(candidate),"candidate_masters":candidate,
                 "closure_mode":"union-plus-candidate","closure_target_count":len(closure),"closure_targets":closure,
                 "reduce_sectors":sectors,"top_level_mode":"full-family-top-sector","top_level_sectors":top,"boundaries":boundaries}
        write_once(cc._manifest_path(F,"masters",base,env),manifest)
        for s in env.one_axis_extensions():
            run_project(spec,cc._project(F,"masters",base,s),s,closure,cc.MANDATORY_NAME)
        r.check_pins(d["evidence"])
        audit=c.AUDIT_DIR/(cc._stem(F,"masters",base,env)+"_audit.json")
        if not audit.exists():
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_candidate_closure","--family",F,"--baseline-seed",BASE,"--solver","masters","--finalize"],cwd=c.ROOT).returncode
            v.require(code in (0,1) and audit.exists(),"Finalize failed")
        a=v.load(audit)
        if not (a["audit_pass"] and a["stable_under_one_axis_extensions"]):
            print("Q30_CLOSURE_REVIEW",audit,flush=True)
            return 2
        ready=c._promotion_ready_path(F)
        if not ready.exists():c._record_promotion_ready(F,BASE,basis_count=len(candidate),basis_source=str(copy),proof_mode="masters-initiate-union-plus-iterative-one-axis-closure",proof_audit=str(audit))
        checked=v.verify_ready(F,ready)
        write_once(c.AUDIT_DIR/"three_loop_q30_stage5_expanded_review.json",{"status":"READY_EVIDENCE_MATCH","family":F,**checked,"parent_diagnostic_sha256":SHA,"union_receipt_sha256":payload["guard_receipt_sha256"]})
        print("Q30_EXPANDED_READY",checked["basis_id"],flush=True)
        return 0
if __name__=="__main__":raise SystemExit(main())
