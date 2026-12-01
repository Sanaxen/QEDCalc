"""Archive only an explicitly verified legacy commit-reserve stopped union.
No deletion and no reuse of incomplete solver state.
"""
import argparse,json,os,subprocess,time
from pathlib import Path
from examples import three_loop_master_basis_batch_controller as ctrl
from examples import three_loop_master_basis_union_reduction as union
from three_loop.master_basis_api import required_envelope
from three_loop.integral_family_classification import ROOT

def validate(project, family, baseline):
    if project.is_symlink() or not project.is_dir():raise RuntimeError("Missing or linked project")
    if (project/"standard_guard_running.lock").exists():raise RuntimeError("Guard lock exists")
    receipt=json.loads((project/"standard_guard_exit.json").read_text(encoding="utf-8"))
    if receipt.get("success") is not False or receipt.get("reason")!="host_stop" or receipt.get("kira_returncode") not in (-15,-9):
        raise RuntimeError("Not a verified legacy host stop")
    if (project/"standard_guard_host_stop").read_text(encoding="utf-8").strip()!="critical commit reserve":
        raise RuntimeError("Not a legacy commit-only stop")
    m=json.loads((project/"qedcalc_union_reduction_manifest.json").read_text(encoding="utf-8"))
    if m.get("family")!=family or m.get("solver")!="masters" or m.get("baseline_seed")!=baseline.tag or Path(m["project"]).resolve()!=project.resolve():
        raise RuntimeError("Union manifest mismatch")
    source=union._default_target_path(family,"masters",baseline)
    if Path(m["source_target_file"]).resolve()!=source.resolve():raise RuntimeError("Unexpected source")
    targets=union._read_targets(source,family)
    if targets!=union._read_targets(project/union.MANDATORY_NAME,family) or union._sha256_targets(targets)!=m["mandatory_target_sha256"] or len(targets)!=m["mandatory_target_count"]:
        raise RuntimeError("Union targets changed")
    if required_envelope(targets,floor=baseline).tag!=m["required_envelope"]:raise RuntimeError("Envelope changed")
    if any(union.AUDIT_DIR.glob(f"three_loop_{family.lower()}_masters_{baseline.tag}_union_*_reduction_audit.json")):
        raise RuntimeError("Existing union audit; review instead")
    return m

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--family",required=True);p.add_argument("--baseline",required=True)
    p.add_argument("--max-families",type=int,default=1)
    args=p.parse_args()
    if os.name!="nt":raise RuntimeError("Windows required")
    if args.max_families<1:raise ValueError("Invalid family limit")
    baseline=union._parse_seed(args.baseline)
    with ctrl._controller_lock():
        if ctrl._family_is_ready(args.family):raise RuntimeError("Family already ready")
        if args.family not in ctrl._select_families(args.family,1)[0]:raise RuntimeError("Family not runnable")
        project=union.project_path(args.family,"masters",baseline)
        manifest=validate(project,args.family,baseline)
        check=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
        if check.returncode!=1 or check.stdout.strip() or check.stderr.strip():raise RuntimeError("Kira process check not clear")
        archive=project.with_name(project.name+"_legacy_commit_stop_"+str(time.time_ns()))
        if archive.exists():raise RuntimeError("Archive collision")
        project.rename(archive)
        print("LEGACY_COMMIT_STOP_ARCHIVED",json.dumps({"original":str(project),"archive":str(archive),"mandatory_targets":manifest["mandatory_target_count"],"envelope":manifest["required_envelope"]}),flush=True)
        return ctrl.run_batch(args.family,args.max_families)

if __name__=="__main__":raise SystemExit(main())
