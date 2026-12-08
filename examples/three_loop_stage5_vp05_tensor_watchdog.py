"""External wall-clock watchdog. No SymPy import in supervisor."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
import shutil

def supervise(command, seconds, disk_path=None, floor=50_000_000_000):
    if seconds<=0:raise ValueError("Positive timeout required")
    start=time.monotonic()
    child=subprocess.Popen(command)
    reason=None
    try:
        while True:
            rc=child.poll()
            if rc is not None:return rc
            remaining=seconds-(time.monotonic()-start)
            if remaining<=0:
                reason="time_ceiling";break
            if disk_path is not None and shutil.disk_usage(disk_path).free<floor:
                reason="disk_reserve";break
            time.sleep(min(0.2,remaining))
    except KeyboardInterrupt:
        reason="interrupt"
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=10)
        if reason:
            print("VP05_TENSOR_WATCHDOG_STOP",json.dumps({"reason":reason,"pid":child.pid,"returncode":child.returncode,"elapsed_s":time.monotonic()-start}),flush=True)
    return 124 if reason=="time_ceiling" else 126 if reason=="disk_reserve" else 130

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--hours",type=float,default=2)
    args=ap.parse_args()
    if not 0<args.hours<=2:ap.error("Budget <=2h")
    root=Path(__file__).resolve().parents[1]
    return supervise([sys.executable,"-u","-m","examples.three_loop_stage5_vp05_parent204_tensor","--hours",str(args.hours)],args.hours*3600,root)
if __name__=="__main__":sys.exit(main())
