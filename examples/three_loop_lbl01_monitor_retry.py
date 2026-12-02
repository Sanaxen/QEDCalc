"""Explicit recovery of LBL01 documented ENOMEM or verified legacy swap stop.
Archive incomplete and prepared-only projects; preserve completed boundary.
"""
import argparse,json,os,subprocess,time,hashlib
from pathlib import Path
from examples import three_loop_master_basis_batch_controller as c
from examples import three_loop_master_basis_candidate_closure as cc

def recover():
    family="LBL01_full";baseline=cc._parse_seed("r9s3d0")
    args=argparse.Namespace(family=family,baseline_seed=baseline,solver="masters")
    spec,base,union,envelope,source,targets,candidate_file,candidate,closure,mode=cc._resolve(args)
    if envelope.tag!="r9s4d2" or len(candidate)!=124 or len(targets)!=809 or len(closure)!=809:
        raise RuntimeError("Unexpected LBL01 scope")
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
    if stopped.exists():
        stop=c._read_json(stopped)
        if stop.get("reason")!="host_stop" or stop.get("success") is not False or stop.get("kira_returncode") not in (-15,-9):
            raise RuntimeError("Not a verified legacy host stop")
        cause=sentinel.read_text(encoding="utf-8").strip()
        if cause=="host interruption or monitoring failure":
            # Narrow recovery authorization: retry5 supplied by operator,
            # WSL meminfo subprocess timeout at 770.979545306 seconds.
            if stop.get("kira_returncode")!=-15 or abs(float(stop.get("elapsed_s",-1))-770.979545306)>0.01 or stop.get("mirror_failures")!=0 or stop.get("mirrored_bytes")!=27185:
                raise RuntimeError("Receipt does not match reviewed retry5")
            if hashlib.sha256(manifest.read_bytes()).hexdigest()!="539ba586db2f169c31c684f68da18c1fbf3a7ba5eec8b72cc6b94899c9114f3b":
                # prepare may rewrite the manifest with reuse metadata;
                # exact closure input comparison above remains mandatory.
                print("LBL01_RETRY5_MANIFEST_REGENERATED",flush=True)
            recovery_reason="reviewed retry5 Windows WSL meminfo timeout"
        else:
            if sentinel.read_text(encoding="utf-8").strip()!="combined pagefile and WSL swap limit":
                raise RuntimeError("Unexpected host stop cause")
            with (bad/"standard_guard_host_metrics.jsonl").open(encoding="utf-8") as f:
                last=None
                for line in f:
                    if line.strip():last=json.loads(line)
            if not last or last.get("reason")!="combined pagefile and WSL swap limit" or last.get("combined_swap_bytes",0)<50*10**9:
                raise RuntimeError("Legacy swap stop sample missing")
            if last.get("combined_swap_bytes")!=last.get("pagefile_used_bytes",-1)+last.get("wsl_swap_bytes",-1) or last.get("free_bytes",0)<50*10**9:
                raise RuntimeError("Invalid stop metrics or inadequate disk reserve")
            recovery_reason="verified legacy combined swap limit"
    else:
        if sentinel.exists():raise RuntimeError("Unexpected host stop without receipt")
        recovery_reason="legacy monitor ENOMEM"
    runtime=("standard_guard_exit.json","standard_guard_metrics.jsonl","standard_guard_host_metrics.jsonl","standard_guard_host_stop","kira_masters_candidate_closure.log","results","tmp","sectormappings","firefly_saves","ff_save","pyred")
    if any((pending/n).exists() for n in runtime):
        raise RuntimeError("d boundary not pristine")
    check=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
    if check.returncode!=1 or check.stdout.strip() or check.stderr.strip():
        raise RuntimeError("Kira process check not clear")
    archive=cc.ROOT/"output"/("lbl01_monitor_retry_archive_"+str(time.time_ns()))
    archive.mkdir()
    evidence={"family":family,"manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
              "reason":recovery_reason,"retained":str(good),"archived":[str(bad),str(pending)]}
    (archive/"recovery.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    for p in (bad,pending):p.rename(archive/p.name)
    print("LBL01_MONITOR_RETRY_ARCHIVED",json.dumps({"archive":str(archive),**evidence}),flush=True)
    return c.run_batch(family,6)

def main():
    if os.name!="nt":raise RuntimeError("Windows required")
    with c._controller_lock():return recover()
if __name__=="__main__":raise SystemExit(main())
