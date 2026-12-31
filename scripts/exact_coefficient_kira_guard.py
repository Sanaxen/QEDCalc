"""WSL guard for isolated exact-coefficient jobs. No default time ceiling."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from standard_stage2_guard import memory, terminate, mirror_chunk

LOG="exact_kira.log"
LOCK="exact_kira_running.lock"
STOP="exact_kira_host_stop"
RECEIPT="exact_kira_exit.json"
METRICS="exact_kira_metrics.jsonl"


def stop_reason(free,elapsed,seconds,host_stop=False):
    if host_stop:
        return "host_stop"
    if free<50*10**9:
        return "disk_stop"
    if seconds is not None and elapsed>=seconds:
        return "time_stop"
    return None


def run(seconds=None):
    project=Path.cwd()
    if not (project/"jobs.yaml").is_file():
        raise ValueError("missing jobs.yaml")
    protected=(LOG,LOCK,STOP,RECEIPT,METRICS,"results","tmp","sectormappings",
               "firefly_saves","ff_save","firefly_saves_alt","pyred")
    if any((project/n).exists() for n in protected):
        raise ValueError("existing solver state; no automatic restart")
    lock=project/LOCK
    with lock.open("x") as f:
        f.write(str(os.getpid()))
    start=time.monotonic();proc=None;code=None;reason="monitor_error";offset=0;failures=0
    try:
        with (project/LOG).open("x",encoding="utf-8") as log,(project/METRICS).open("x",encoding="utf-8") as met:
            def mirror():
                nonlocal offset,failures
                offset,more,failed=mirror_chunk(project/LOG,offset,lambda data:print(data,end="",flush=True))
                failures+=int(failed)
                return more
            while True:
                ram,swap=memory();free=min(shutil.disk_usage(project).free,shutil.disk_usage("/mnt/c").free)
                elapsed=time.monotonic()-start
                reason=stop_reason(free,elapsed,seconds,(project/STOP).exists())
                met.write(json.dumps({"elapsed_s":elapsed,"ram_bytes":ram,"swap_bytes":swap,"free_bytes":free,"reason":reason})+"\n");met.flush()
                if proc is not None and proc.poll() is not None:
                    code=proc.returncode;reason="kira_exit";break
                if reason:
                    if proc is not None:
                        terminate(proc);code=proc.returncode
                    break
                if proc is None:
                    check=subprocess.run(["pgrep","-x","kira"],capture_output=True)
                    if check.returncode!=1:
                        raise RuntimeError("Kira already running or process check failed")
                    proc=subprocess.Popen(["kira","jobs.yaml"],stdout=log,stderr=subprocess.STDOUT,
                          start_new_session=True,env={**os.environ,"FERMATPATH":str(Path.home()/"fermat/Ferl7/fer64")})
                if ram>=18*1024**3 or swap>=30*10**9 or free<100*10**9:
                    print("EXACT_KIRA_RESOURCE_WARNING",ram,swap,free,flush=True)
                mirror()
                time.sleep(5)
            for _ in range(256):
                if not mirror():
                    break
    except (Exception,KeyboardInterrupt) as exc:
        reason="interrupt" if isinstance(exc,KeyboardInterrupt) else "monitor_error"
        print("EXACT_KIRA_GUARD_ERROR",repr(exc),flush=True)
    finally:
        if proc is not None and proc.poll() is None:
            terminate(proc)
        if proc is not None:
            code=proc.returncode
        obj={"reason":reason,"kira_returncode":code,"success":reason=="kira_exit" and code==0,
             "elapsed_s":time.monotonic()-start,"mirror_failures":failures,"mirrored_bytes":offset}
        tmp=project/(RECEIPT+".tmp")
        with tmp.open("x") as f:
            json.dump(obj,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,project/RECEIPT)
        lock.unlink()
        print("EXACT_KIRA_GUARD_RESULT",json.dumps(obj),flush=True)
    return 0 if obj["success"] else 125


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--hours",type=int,choices=(2,12,24))
    a=p.parse_args();raise SystemExit(run(None if a.hours is None else a.hours*3600))
