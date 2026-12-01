"""Windows launcher for the standard WSL monitor. Never deletes runtime state."""
import argparse,ctypes,json,os,shutil,subprocess,time,hashlib
from pathlib import Path
from three_loop.integral_family_classification import ROOT
GB=10**9
GIB=1024**3

def host_reason(project):
    system=Path(os.environ.get("SystemDrive","C:")+"/")
    free=min(shutil.disk_usage(project).free,shutil.disk_usage(system).free)
    if free<50*GB:return "disk reserve"
    if free<100*GB:print("STANDARD_HOST_DISK_WARNING",free,flush=True)
    class M(ctypes.Structure):
        _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(x,ctypes.c_ulonglong) for x in ("total","available","total_page","available_page","total_virtual","available_virtual","extended")]
    m=M();m.length=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise RuntimeError("Host memory query failed")
    if m.available<8*GIB:print("STANDARD_HOST_RAM_WARNING",m.available,flush=True)
    if m.available_page<512*1024**2:return "critical commit reserve"
    return None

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
    reason=host_reason(project)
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
            reason=host_reason(project)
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
