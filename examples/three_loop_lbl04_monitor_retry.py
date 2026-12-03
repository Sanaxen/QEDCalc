"""Explicit recovery of LBL04 reviewed retry6 pagefile CIM timeout.
Archive incomplete and prepared-only projects; preserve completed boundary.
"""
import argparse,json,os,subprocess,time,hashlib
from pathlib import Path
from examples import three_loop_master_basis_batch_controller as c
from examples import three_loop_master_basis_candidate_closure as cc

def recover():
    family="LBL04_full";baseline=cc._parse_seed("r9s3d0")
    args=argparse.Namespace(family=family,baseline_seed=baseline,solver="masters")
    spec,base,union,envelope,source,targets,candidate_file,candidate,closure,mode=cc._resolve(args)
    if envelope.tag!="r9s4d2" or len(candidate)!=206 or len(targets)!=1069 or len(closure)!=1069:
        raise RuntimeError("Unexpected LBL04 scope")
    manifest=cc._manifest_path(family,"masters",base,envelope)
    m=c._read_json(manifest)
    if m.get("closure_targets")!=closure or m.get("candidate_masters")!=candidate or Path(m["union_reduction_audit"]).resolve()!=union.resolve():
        raise RuntimeError("Closure manifest mismatch")
    if (manifest.with_name(manifest.name.replace("_manifest.json","_audit.json"))).exists():
        raise RuntimeError("Existing closure audit; review")
    if c._family_is_ready(family) or family in c._load_deferred()["active"]:
        raise RuntimeError("Unexpected ready/deferred family")
    projects={seed.tag:cc._project(family,"masters",base,seed) for seed in envelope.one_axis_extensions()}
    for tag,p in projects.items():
        if not p.is_dir() or p.is_symlink() or (p/"standard_guard_running.lock").exists():
            raise RuntimeError("Missing, linked or locked project: "+str(p))
        if cc._read_integrals(p/cc.MANDATORY_NAME,family)!=closure or not (p/"jobs.yaml").is_file():
            raise RuntimeError("Input mismatch: "+str(p))
    good=projects["r10s4d2"]
    receipt=c._read_json(good/"standard_guard_exit.json")
    if receipt.get("success") is not True or receipt.get("reason")!="kira_exit" or receipt.get("kira_returncode")!=0 or not cc._reusable_masters_project(good,family,closure)[0]:
        raise RuntimeError("Completed r boundary not verified")
    bad=projects["r9s5d2"];pending=projects["r9s4d3"]
    if not all((bad/n).is_file() for n in ("standard_guard_metrics.jsonl","standard_guard_host_metrics.jsonl","kira_masters_candidate_closure.log")):
        raise RuntimeError("Interrupted boundary evidence missing")
    stopped=bad/"standard_guard_exit.json"
    sentinel=bad/"standard_guard_host_stop"
    stop=c._read_json(stopped)
    if stop.get("reason")!="host_stop" or stop.get("success") is not False or stop.get("kira_returncode")!=-15:
        raise RuntimeError("Not the reviewed retry6 host stop")
    if sentinel.read_text(encoding="utf-8").strip()!="host interruption or monitoring failure":
        raise RuntimeError("Unexpected host stop cause")
    if abs(float(stop.get("elapsed_s",-1))-13615.120066535994)>0.01 or stop.get("mirror_failures")!=0 or stop.get("mirrored_bytes")!=52890:
        raise RuntimeError("Receipt does not match reviewed retry6")
    recovery_reason="reviewed retry6 Windows pagefile CIM timeout"
    runtime=("standard_guard_exit.json","standard_guard_metrics.jsonl","standard_guard_host_metrics.jsonl","standard_guard_host_stop","kira_masters_candidate_closure.log","results","tmp","sectormappings","firefly_saves","ff_save","pyred")
    if any((pending/n).exists() for n in runtime):
        raise RuntimeError("d boundary not pristine")
    check=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
    if check.returncode!=1 or check.stdout.strip() or check.stderr.strip():
        raise RuntimeError("Kira process check not clear")
    archive=cc.ROOT/"output"/("lbl04_monitor_retry_archive_"+str(time.time_ns()))
    archive.mkdir()
    evidence={"family":family,"manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
              "reason":recovery_reason,"retained":str(good),"archived":[str(bad),str(pending)]}
    (archive/"recovery.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    for p in (bad,pending):p.rename(archive/p.name)
    print("LBL04_MONITOR_RETRY_ARCHIVED",json.dumps({"archive":str(archive),**evidence}),flush=True)
    return c.run_batch(family,3)

def main():
    if os.name!="nt":raise RuntimeError("Windows required")
    with c._controller_lock():return recover()
if __name__=="__main__":raise SystemExit(main())
