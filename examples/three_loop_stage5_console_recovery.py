"""One-time recovery of the user-confirmed December 5 Q27 console interruption."""
import os
import subprocess
import shutil
from pathlib import Path
from examples import three_loop_stage5_recovery_run as r
from examples import three_loop_stage4_promotion_review as v

c=r.c
def main():
    output=(c.ROOT/"output").resolve()
    original,rows=r.load_original(c.AUDIT_DIR/r.REPORT)
    r.require(v.digest(c.DEFERRED_PATH)==original["ledger_sha256"],"Ledger changed")
    r.require(shutil.disk_usage(output).free>=r.FLOOR,"Disk reserve")
    p=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
    r.require(p.returncode==1 and not p.stdout.strip(),"Kira active or check failed")
    progress=v.load(c.AUDIT_DIR/(r.RUN_ID+"_progress.json"))
    r.require(progress["source_sha256"]==r.REPORT_SHA and set(progress["families"])=={"Q21_full","Q23_full"},"Unexpected progress")
    r.require(progress["families"]["Q21_full"]["status"]=="READY_EVIDENCE_MATCH" and progress["families"]["Q23_full"]["status"]=="CLOSURE_REVIEW","Unexpected prior results")
    row=rows["Q27_full"];pins=r.validate_original(row,output)
    b=next(b for b in row["boundaries"] if b["seed"]=="r9s5d2")
    project=Path(b["project"]);archive=r.archive_path(project)
    interrupted=project.with_name(r.RUN_ID+"_console_interrupted_"+project.name)
    r.plain(archive,output)
    original_pins={str(archive/Path(p).relative_to(project)):h for p,h in pins.items() if Path(p).is_relative_to(project)}
    r.check_pins(original_pins)
    lock=c.CONTROL_LOCK
    saved=lock.with_name(lock.name+".stage5a_console_interrupted")
    if lock.exists():
        pid=int(lock.read_text().strip())
        r.require(pid>0,"Invalid controller PID")
        # Fail closed if the recorded PID is still in use (even if recycled).
        p=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",
            f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ exit 3 }} else {{ exit 0 }}"],capture_output=True,timeout=30)
        r.require(p.returncode==0,"Controller PID still present or check failed")
        r.require(not saved.exists(),"Archived controller lock already exists")
        lock.rename(saved)
    else:
        r.require(saved.is_file(),"No reviewed controller lock")
    with c._controller_lock():
        r.require(not interrupted.exists(),"Interrupted archive already exists; use normal recovery BAT")
        r.plain(project,output)
        r.verify_inputs(project,r.pinned_project_inputs(project,pins))
        r.require(v.digest(project/r.INPUTS[-1])==v.digest(archive/r.INPUTS[-1]),"Manifest changed")
        r.require(not (project/"standard_guard_exit.json").exists() and (project/"standard_guard_running.lock").is_file(),"Unexpected interruption state")
        r.require(all((project/f).exists() for f in ("results","tmp","sectormappings","standard_guard_metrics.jsonl","standard_guard_host_metrics.jsonl")),"Missing interrupted runtime")
        project.rename(interrupted)
        print("STAGE5_INTERRUPTED_ARCHIVED",interrupted,flush=True)
    return r.main()

if __name__=="__main__":
    raise SystemExit(main())
