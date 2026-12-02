"""WSL-only monitored Kira launch, preserving original project artifacts.
No change to Kira arguments or ordering. Sampled limits, not hard memory quotas.
"""
import argparse,json,os,shutil,signal,subprocess,time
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
    if free<60*GB:return "disk_stop"
    if swap>=50*GB:return "swap_stop"
    # RAM pressure alone is advisory: allow Linux to use configured swap.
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
            def mirror():
                nonlocal offset
                with (project/args.log).open("rb") as f:
                    f.seek(offset);data=f.read(65536);offset=f.tell()
                if data:print(data.decode("utf-8","replace"),end="",flush=True)
                return bool(data)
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
            while mirror():pass
        result={"reason":reason,"kira_returncode":code,"success":reason=="kira_exit" and code==0,"elapsed_s":time.monotonic()-start}
        tmp=receipt.with_suffix(".tmp")
        with tmp.open("x") as f:json.dump(result,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,receipt)
        print("STANDARD_GUARD_RESULT",json.dumps(result),flush=True)
        return 0 if result["success"] else 125 if reason!="kira_exit" else 1
    finally:
        if proc is not None and proc.poll() is None:terminate(proc)
        lock.unlink()

if __name__=="__main__":raise SystemExit(main())
