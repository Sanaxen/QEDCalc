import sys,time,unittest
from examples.three_loop_stage5_vp05_tensor_watchdog import supervise
class TestWatchdog(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(supervise([sys.executable,"-c","raise SystemExit(7)"],10),7)
    def test_timeout(self):
        start=time.monotonic()
        self.assertEqual(supervise([sys.executable,"-c","while True: pass"],0.5),124)
        self.assertLess(time.monotonic()-start,5)
    def test_disk(self):
        from pathlib import Path
        self.assertEqual(supervise([sys.executable,"-c","import time;time.sleep(60)"],10,Path.cwd(),10**30),126)
