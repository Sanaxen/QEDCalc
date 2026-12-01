"""Windows launcher for the standard WSL monitor. Never deletes runtime state."""
import argparse,ctypes,json,os,shutil,subprocess,time,hashlib
from pathlib import Path
from three_loop.integral_family_classification import ROOT
GB=10**9
GIB=1024**3

def system_memory():
    class P(ctypes.Structure):
        _fields_=[("cb",ctypes.c_ulong)]+[(name,ctypes.c_size_t) for name in
            ("CommitTotal","CommitLimit","CommitPeak","PhysicalTotal","PhysicalAvailable",
             "SystemCache","KernelTotal","KernelPaged","KernelNonpaged","PageSize")]+[
             (name,ctypes.c_ulong) for name in ("HandleCount","ProcessCount","ThreadCount")]
    p=P();p.cb=ctypes.sizeof(p)
    if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p),p.cb):
        raise RuntimeError("GetPerformanceInfo failed")
    if not p.PageSize or not p.CommitLimit:
        raise RuntimeError("Invalid performance counters")
    return {"commit_total_bytes":p.CommitTotal*p.PageSize,
            "commit_limit_bytes":p.CommitLimit*p.PageSize,
            "commit_available_bytes":max(0,p.CommitLimit-p.CommitTotal)*p.PageSize,
            "physical_available_bytes":p.PhysicalAvailable*p.PageSize}

def pagefile_usage():
    # CIM reports actual pagefile usage in MiB, not reserved commit.
    raw=subprocess.check_output(["powershell.exe","-NoProfile","-NonInteractive","-Command",
        "$ErrorActionPreference='Stop'; @(Get-CimInstance Win32_PageFileUsage | Select-Object Name,AllocatedBaseSize,CurrentUsage) | ConvertTo-Json -Compress"],text=True,timeout=20).strip()
    if not raw:raise RuntimeError("No pagefile counters")
    rows=json.loads(raw)
    if isinstance(rows,dict):rows=[rows]
    if not isinstance(rows,list) or not rows:raise RuntimeError("Invalid pagefile counters")
    for row in rows:
        if not isinstance(row.get("Name"),str) or not all(isinstance(row.get(k),int) and row[k]>=0 for k in ("AllocatedBaseSize","CurrentUsage")):
            raise RuntimeError("Invalid pagefile usage")
    return rows

def wsl_swap():
    raw=subprocess.check_output(["wsl.exe","--exec","cat","/proc/meminfo"],text=True,timeout=20)
    values={}
    for line in raw.splitlines():
        key,_,value=line.partition(":")
        if key in ("SwapTotal","SwapFree"):values[key]=int(value.split()[0])*1024
    if set(values)!={"SwapTotal","SwapFree"} or not 0<=values["SwapFree"]<=values["SwapTotal"]:
        raise RuntimeError("Invalid WSL swap counters")
    return values["SwapTotal"]-values["SwapFree"]

def resource_reason(free,pagefile,swap):
    if free<50*GB:return "disk reserve"
    if pagefile+swap>=50*GB:return "combined pagefile and WSL swap limit"
    return None

def host_sample(project):
    rows=pagefile_usage()
    # Include the project, system, and all pagefile volumes.
    volumes=[project,Path(os.environ.get("SystemDrive","C:")+"/")]
    volumes.extend(Path(row["Name"]).anchor for row in rows)
    free=min(shutil.disk_usage(p).free for p in volumes)
    data=system_memory()
    data.update({"pagefiles":rows,"pagefile_used_bytes":sum(row["CurrentUsage"] for row in rows)*1024**2,
                 "wsl_swap_bytes":wsl_swap(),"free_bytes":free})
    data["combined_swap_bytes"]=data["pagefile_used_bytes"]+data["wsl_swap_bytes"]
    data["reason"]=resource_reason(free,data["pagefile_used_bytes"],data["wsl_swap_bytes"])
    if data["physical_available_bytes"]<8*GIB:print("STANDARD_HOST_RAM_WARNING",data["physical_available_bytes"],flush=True)
    if data["commit_available_bytes"]<4*GIB:print("STANDARD_HOST_COMMIT_WARNING",data["commit_available_bytes"],flush=True)
    if free<100*GB:print("STANDARD_HOST_DISK_WARNING",free,flush=True)
    if data["combined_swap_bytes"]>=30*GB:print("STANDARD_HOST_SWAP_WARNING",data["combined_swap_bytes"],flush=True)
    return data

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--project",type=Path,required=True);ap.add_argument("--log",required=True)
    ap.add_argument("--seconds",type=int,default=43200)
    args=ap.parse_args()
    if not 10<=args.seconds<=43200:ap.error("Invalid time ceiling")
    if os.name!="nt":raise RuntimeError("Windows WSL launcher required")
    project=args.project.resolve()
    if project.parent!=(ROOT/"output").resolve() or not project.name.startswith("kira_"):raise RuntimeError("Unexpected project scope")
    receipt=project/"standard_guard_exit.json";sentinel=project/"standard_guard_host_stop"
    if any(p.exists() for p in (receipt,sentinel,project/"standard_guard_running.lock")):raise RuntimeError("Existing guard state; review before retry")
    host_metrics=project/"standard_guard_host_metrics.jsonl"
    if host_metrics.exists():raise RuntimeError("Existing host metrics; review before retry")
    def record_sample():
        data=host_sample(project)
        data["timestamp"]=time.time()
        with host_metrics.open("a",encoding="utf-8") as f:
            f.write(json.dumps(data)+"\n");f.flush()
        if data["reason"]:print("STANDARD_HOST_STOP",json.dumps(data),flush=True)
        return data["reason"]
    reason=record_sample()
    if reason:raise RuntimeError("Host preflight: "+reason)
    # Use wslpath from the default distribution, same one used by legacy BATs.
    script=subprocess.check_output(["wsl.exe","--exec","wslpath","-a",str(ROOT/"scripts/standard_stage2_guard.py")],text=True,timeout=30).strip()
    cmd=["wsl.exe","--cd",str(project),"python3",script,"--log",args.log,"--seconds",str(args.seconds)]
    proc=subprocess.Popen(cmd)
    requested=False
    def stop(why):
        nonlocal requested
        if not requested:
            with sentinel.open("x",encoding="utf-8") as f:f.write(why+"\n")
            requested=True
    try:
        while proc.poll() is None:
            reason=record_sample()
            if reason:stop(reason)
            if requested:
                # Linux monitor owns solver process-group termination.
                proc.wait(timeout=45);break
            time.sleep(5)
    except BaseException:
        stop("host interruption or monitoring failure")
        # Do not start another job if Linux termination cannot be confirmed.
        proc.wait(timeout=45)
        raise
    if not receipt.is_file():raise RuntimeError("No guard receipt; review solver state")
    result=json.loads(receipt.read_text(encoding="utf-8"))
    if proc.returncode==0 and result.get("success") is True and result.get("reason")=="kira_exit" and result.get("kira_returncode")==0:return 0
    if proc.returncode==125 and result.get("success") is False and result.get("reason") in ("ram_stop","swap_stop","time_stop","disk_stop","host_stop"):
        print("STANDARD_VERIFIED_GUARD_STOP",result,flush=True)
        # Only local RAM/time ceilings may permit moving on. Global pressure
        # (swap/disk/host), or a preflight stop before launch, stops the batch.
        if result.get("reason") in ("ram_stop","time_stop") and result.get("kira_returncode") in (-15,-9):
            token=os.environ.get("QEDCALC_GUARD_TOKEN")
            event=os.environ.get("QEDCALC_GUARD_EVENT")
            if token and event:
                with Path(event).open("x",encoding="utf-8") as f:
                    json.dump({"token":token,"project":str(project),"receipt_sha256":hashlib.sha256(receipt.read_bytes()).hexdigest(),"reason":result["reason"]},f)
                    f.flush();os.fsync(f.fileno())
                return 125
        return 126
    return 1

if __name__=="__main__":raise SystemExit(main())
