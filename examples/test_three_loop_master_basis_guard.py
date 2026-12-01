import unittest,tempfile,json,hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from examples import three_loop_master_basis_batch_controller as c
from scripts.standard_stage2_guard import stop_reason,GIB,GB

class TestGuard(unittest.TestCase):
    def test_limits(self):
        self.assertIsNone(stop_reason(21*GIB,49*GB,50*GB,1,43200))
        self.assertEqual(stop_reason(22*GIB,0,100*GB,1,43200),"ram_stop")
        self.assertEqual(stop_reason(0,50*GB,100*GB,1,43200),"swap_stop")
        self.assertEqual(stop_reason(0,0,50*GB-1,1,43200),"disk_stop")
        self.assertEqual(stop_reason(0,0,100*GB,43200,43200),"time_stop")
        self.assertEqual(stop_reason(0,0,100*GB,1,43200,True),"host_stop")

    def test_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);audit=root/"audit";audit.mkdir()
            project=root/"output"/"kira_q28_full_masters_r7s3d0";project.mkdir(parents=True)
            receipt=project/"standard_guard_exit.json"
            def launch(cmd,cwd,env):
                receipt.write_text(json.dumps({"success":False,"reason":"ram_stop","kira_returncode":-15}),encoding="utf-8")
                Path(env["QEDCALC_GUARD_EVENT"]).write_text(json.dumps({"token":env["QEDCALC_GUARD_TOKEN"],"project":str(project),"receipt_sha256":hashlib.sha256(receipt.read_bytes()).hexdigest(),"reason":"ram_stop"}),encoding="utf-8")
                return SimpleNamespace(returncode=125)
            with patch.object(c,"ROOT",root),patch.object(c,"AUDIT_DIR",audit):
                with patch.object(c.subprocess,"run",side_effect=launch):
                    with self.assertRaises(c.VerifiedGuardStop):c._guarded_bat(["dummy"],"Q28_full")
                    with self.assertRaises(c.ProtectedExecutionStop):c._guarded_bat(["dummy"],"Q21_full")
                for code in (1,125,126):
                    with patch.object(c.subprocess,"run",return_value=SimpleNamespace(returncode=code)):
                        with self.assertRaises(c.ProtectedExecutionStop):c._guarded_bat(["dummy"],"Q28_full")
                with patch.object(c.subprocess,"run",return_value=SimpleNamespace(returncode=0)):
                    self.assertEqual(c._guarded_bat(["dummy"],"Q28_full").returncode,0)

if __name__=="__main__":unittest.main()
