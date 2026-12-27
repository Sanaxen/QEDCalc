"""WSL-only monitored Kira launch, preserving original project artifacts.
No change to Kira arguments or ordering. Sampled limits, not hard memory quotas.
"""
import argparse,errno,json,os,shutil,signal,subprocess,time
import sys
from pathlib import Path

GIB=1024**3
GB=10**9

def memory():
    values={}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key,_,value=line.partition(":")
        if key in ("MemTotal","MemAvailable","SwapTotal","SwapFree"):
            values[key]=int(value.split()[0])*1024
    if len(values)!=4 or values["MemTotal"]<=0 or not 0<=values["MemAvailable"]<=values["MemTotal"] or not 0<=values["SwapFree"]<=values["SwapTotal"]:
        raise RuntimeError("Invalid WSL memory counters")
    return values["MemTotal"]-values["MemAvailable"],values["SwapTotal"]-values["SwapFree"]

def stop_reason(ram,swap,free,elapsed,seconds,host_stop=False):
    if host_stop:return "host_stop"
    if free<50*GB:return "disk_stop"
    # RAM and swap pressure are advisory; use actual free storage.
    if elapsed>=seconds:return "time_stop"
    return None

def terminate(proc):
    # A dedicated session isolates the launched solver and its children.
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid,signal.SIGKILL);proc.wait()
    # Also reap any surviving members after the leader exited.
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass

def mirror_chunk(path, offset, emit):
    """Optional display only. Preserve offset on transient I/O failure."""
    try:
        with path.open("rb", buffering=0) as f:
            f.seek(offset)
            data=f.read(4096)
        if data:
            emit(data.decode("utf-8","replace"))
        return offset+len(data), bool(data), False
    except (OSError, MemoryError) as exc:
        if isinstance(exc,OSError) and exc.errno not in (errno.ENOMEM,errno.EAGAIN,errno.EINTR,errno.EIO,errno.EPIPE):
            raise
        return offset, False, True

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--log",required=True)
    ap.add_argument("--seconds",type=int,default=43200)
    args=ap.parse_args()
    if not 10<=args.seconds<=43200:ap.error("Invalid time ceiling")
    project=Path.cwd()
    if Path(args.log).name!=args.log or not (project/"jobs.yaml").is_file():ap.error("Invalid project/log")
    receipt=project/"standard_guard_exit.json"
    metrics=project/"standard_guard_metrics.jsonl"
    sentinel=project/"standard_guard_host_stop"
    lock=project/"standard_guard_running.lock"
    if any(p.exists() for p in (receipt,metrics,sentinel,project/args.log,lock)):
        raise RuntimeError("Existing run evidence; refuse overwrite")
    if any((project/name).exists() for name in ("results","sectormappings","tmp","firefly_saves","ff_save","firefly_saves_alt","pyred")):
        raise RuntimeError("Existing solver state; refuse overwrite")
    with lock.open("x") as f:f.write(str(os.getpid()))
    proc=None;start=time.monotonic();reason=None;code=None
    try:
        def sample():
            ram,swap=memory()
            free=min(shutil.disk_usage(project).free,shutil.disk_usage("/mnt/c").free)
            elapsed=time.monotonic()-start
            return ram,swap,free,elapsed
        with (project/args.log).open("x",encoding="utf-8") as log,metrics.open("x",encoding="utf-8") as met:
            offset=0
            mirror_failures=0
            def mirror():
                nonlocal offset,mirror_failures
                offset,more,failed=mirror_chunk(project/args.log,offset,
                    lambda data:print(data,end="",flush=True))
                if failed:
                    mirror_failures+=1
                    # Display failure must not interrupt resource checks.
                    # Raw Kira stdout remains in the project log.
                    if mirror_failures==1 or mirror_failures%12==0:
                        try:print("STANDARD_LOG_MIRROR_RETRY",mirror_failures,flush=True)
                        except (OSError,MemoryError):pass
                return more
            while True:
                ram,swap,free,elapsed=sample()
                reason=stop_reason(ram,swap,free,elapsed,args.seconds,sentinel.exists())
                met.write(json.dumps({"elapsed_s":elapsed,"ram_bytes":ram,"swap_bytes":swap,"free_bytes":free,"reason":reason})+"\n");met.flush()
                if ram>=18*GIB or swap>=30*GB or free<100*GB:
                    print("STANDARD_GUARD_WARNING",ram,swap,free,flush=True)
                if proc is not None and proc.poll() is not None:
                    code=proc.returncode;reason="kira_exit";break
                if reason:
                    if proc is not None:terminate(proc);code=proc.returncode
                    break
                if proc is None:
                    # Refuse a concurrent Kira process, even outside the standard controller.
                    check=subprocess.run(["pgrep","-x","kira"],capture_output=True,text=True)
                    if check.returncode!=1:raise RuntimeError("Existing Kira process or failed process check")
                    proc=subprocess.Popen(["kira","jobs.yaml"],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,"FERMATPATH":str(Path.home()/"fermat/Ferl7/fer64")})
                mirror()
                code=proc.poll()
                if code is not None:reason="kira_exit";break
                time.sleep(5)
            # Bound final display work. Full raw log remains authoritative.
            for _ in range(256):
                if not mirror():break
        result={"reason":reason,"kira_returncode":code,"success":reason=="kira_exit" and code==0,"elapsed_s":time.monotonic()-start,"mirror_failures":mirror_failures,"mirrored_bytes":offset}
        tmp=receipt.with_suffix(".tmp")
        with tmp.open("x") as f:json.dump(result,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,receipt)
        print("STANDARD_GUARD_RESULT",json.dumps(result),flush=True)
        return 0 if result["success"] else 125 if reason!="kira_exit" else 1
    except (Exception, KeyboardInterrupt) as exc:
        # Essential monitoring failure: never mark the run successful.
        # First terminate/reap the solver, then attempt durable failure evidence.
        if proc is not None:
            if proc.poll() is None:terminate(proc)
            code=proc.returncode
        result={"reason":"interrupt" if isinstance(exc,KeyboardInterrupt) else "monitor_error","kira_returncode":code,"success":False,
                "elapsed_s":time.monotonic()-start,"error_type":type(exc).__name__,
                "errno":getattr(exc,"errno",None)}
        if not receipt.exists():
            tmp=receipt.with_suffix(".error.tmp")
            with tmp.open("x",encoding="utf-8") as f:
                json.dump(result,f);f.flush();os.fsync(f.fileno())
            os.replace(tmp,receipt)
        print("STANDARD_GUARD_RESULT",json.dumps(result),flush=True)
        return 126
    finally:
        if proc is not None and proc.poll() is None:terminate(proc)
        lock.unlink()

if __name__=="__main__":raise SystemExit(main())
