"""Windows native child supervisor: actual commit headroom, disk, elapsed time."""
import ctypes,json,shutil,subprocess,sys,time
from ctypes import wintypes
from pathlib import Path

class Perf(ctypes.Structure):
    _fields_=[("cb",wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in ("CommitTotal","CommitLimit","CommitPeak","PhysicalTotal","PhysicalAvailable","SystemCache","KernelTotal","KernelPaged","KernelNonpaged","PageSize")]+[(k,wintypes.DWORD) for k in ("HandleCount","ProcessCount","ThreadCount")]
def sample():
    q=Perf();q.cb=ctypes.sizeof(q)
    api=ctypes.windll.psapi.GetPerformanceInfo
    api.argtypes=[ctypes.POINTER(Perf),wintypes.DWORD];api.restype=wintypes.BOOL
    if not api(ctypes.byref(q),q.cb):raise OSError("GetPerformanceInfo failed")
    return {"commit_available":(q.CommitLimit-q.CommitTotal)*q.PageSize,"physical_available":q.PhysicalAvailable*q.PageSize,"commit_total":q.CommitTotal*q.PageSize,"commit_limit":q.CommitLimit*q.PageSize}
def reason(v,free,elapsed,seconds):
    if free<50_000_000_000:return "disk_reserve"
    if v["commit_available"]<2*1024**3:return "commit_reserve"
    if seconds is not None and elapsed>=seconds:return "time_ceiling"
    return None
def supervise(command,seconds,root):
    st=time.monotonic()
    why=reason(sample(),shutil.disk_usage(root).free,0,seconds)
    if why:
        print("VP05_NATIVE_GUARD_STOP",json.dumps({"reason":why,"started":False}),flush=True);return 126
    child=subprocess.Popen(command);last=-60
    try:
        while child.poll() is None:
            elapsed=time.monotonic()-st;v=sample();free=shutil.disk_usage(root).free
            why=reason(v,free,elapsed,seconds)
            if elapsed-last>=60:
                print("VP05_NATIVE_RESOURCE",json.dumps({**v,"disk_free":free,"elapsed_s":elapsed}),flush=True);last=elapsed
            if why:break
            time.sleep(.25)
        if why is None:return child.returncode
    except KeyboardInterrupt:why="interrupt"
    except Exception as exc:
        why="monitor_failure";print(repr(exc),flush=True)
    finally:
        if child.poll() is None:child.kill();child.wait()
    print("VP05_NATIVE_GUARD_STOP",json.dumps({"reason":why,"elapsed_s":time.monotonic()-st}),flush=True)
    return 124 if why=="time_ceiling" else 126
if __name__=="__main__":
    sys.exit(supervise([sys.executable,"-u","-m","examples.three_loop_stage5_vp05_203_tensor_resume"],43200,Path.cwd()))
