import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

@unittest.skipUnless(sys.platform.startswith("linux"), "WSL/Linux process groups")
class InterruptTest(unittest.TestCase):
    def test_interrupt_reaps_child_and_records_stop(self):
        script=Path(__file__).resolve().parents[1]/"scripts"/"standard_stage2_guard.py"
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"jobs.yaml").touch()
            for name,body in (("pgrep","exit 1"),("kira","echo $$ > child.pid\nexec sleep 30")):
                path=root/name
                path.write_text("#!/bin/sh\n"+body+"\n")
                path.chmod(0o700)
            code=("import runpy,shutil,types,sys; "
                  "shutil.disk_usage=lambda p:types.SimpleNamespace(free=10**12); "
                  "runpy.run_path(sys.argv[1],run_name='__main__')")
            # Set argv for the actual script in an isolated subprocess.
            code=code.replace("runpy.run_path(sys.argv[1]", "sys.argv.pop(0); runpy.run_path(sys.argv[0]")
            with subprocess.Popen([sys.executable,"-c",code,str(script),"--log","trial.log"],
                    cwd=d,env={**os.environ,"PATH":d+":"+os.environ["PATH"]}) as guard:
                try:
                    for _ in range(200):
                        if (root/"child.pid").exists() and (root/"child.pid").stat().st_size:break
                        time.sleep(.025)
                    pid=int((root/"child.pid").read_text())
                    guard.send_signal(signal.SIGINT)
                    self.assertEqual(guard.wait(timeout=15),126)
                    result=json.loads((root/"standard_guard_exit.json").read_text())
                    self.assertFalse(result["success"])
                    self.assertEqual(result["reason"],"interrupt")
                    self.assertIn(result["kira_returncode"],(-15,-9))
                    self.assertFalse((root/"standard_guard_running.lock").exists())
                    with self.assertRaises(ProcessLookupError):os.kill(pid,0)
                finally:
                    if guard.poll() is None:guard.kill()
