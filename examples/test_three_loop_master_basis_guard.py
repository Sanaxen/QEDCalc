import unittest,tempfile,json,hashlib,errno
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from examples import three_loop_master_basis_batch_controller as c
from scripts.standard_stage2_guard import stop_reason,mirror_chunk,GIB,GB

class TestGuard(unittest.TestCase):
    def test_limits(self):
        self.assertIsNone(stop_reason(21*GIB,49*GB,60*GB,1,43200))
        self.assertIsNone(stop_reason(22*GIB,0,100*GB,1,43200))
        self.assertIsNone(stop_reason(30*GIB,49*GB,100*GB,1,43200))
        self.assertIsNone(stop_reason(30*GIB,50*GB,100*GB,1,43200))
        self.assertIsNone(stop_reason(0,100*GB,50*GB,1,43200))
        self.assertEqual(stop_reason(0,100*GB,50*GB-1,1,43200),"disk_stop")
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


    def test_refinement_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            audit_dir=Path(tmp)
            audit=audit_dir/"three_loop_q28_full_masters_r7s3d0_candidate_r7s3d0_closure_audit.json"
            cmd=["cmd.exe","/d","/c","run_three_loop_master_basis_candidate_closure.bat","Q28_full","r7s3d0","masters"]
            payload={"family":"Q28_full","baseline_seed":"r7s3d0","solver":"masters","audit_pass":False,
                     "boundary_rows":[{"stable":True},{"stable":True},{"refinement_candidate":True}]}
            def launch(cmd,cwd,env):
                audit.write_text(json.dumps(payload),encoding="utf-8")
                Path(env["QEDCALC_GUARD_EVENT"]).write_text(json.dumps({"token":env["QEDCALC_GUARD_TOKEN"],"kind":"closure_refinement","audit":str(audit),"sha256":hashlib.sha256(audit.read_bytes()).hexdigest()}),encoding="utf-8")
                return SimpleNamespace(returncode=31)
            with patch.object(c,"AUDIT_DIR",audit_dir):
                with patch.object(c.subprocess,"run",side_effect=launch):
                    self.assertEqual(c._guarded_bat(cmd,"Q28_full").returncode,31)
                    payload["boundary_rows"][2]["new_masters"]=["unexpected"]
                    with self.assertRaises(c.ProtectedExecutionStop):c._guarded_bat(cmd,"Q28_full")
                with patch.object(c.subprocess,"run",return_value=SimpleNamespace(returncode=31)):
                    with self.assertRaises(c.ProtectedExecutionStop):c._guarded_bat(cmd,"Q28_full")

    def test_mismatch_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            audit=Path(tmp)/"closure.json"
            audit.write_text("{}",encoding="utf-8")
            cmd=["cmd.exe","/d","/c","run_three_loop_master_basis_candidate_closure.bat","Q30_full","r9s3d0","masters"]
            def launch(cmd,cwd,env):
                Path(env["QEDCALC_GUARD_EVENT"]).write_text(json.dumps({"token":env["QEDCALC_GUARD_TOKEN"],"kind":"closure_new_masters","audit":str(audit),"sha256":hashlib.sha256(audit.read_bytes()).hexdigest()}),encoding="utf-8")
                return SimpleNamespace(returncode=32)
            with patch.object(c,"AUDIT_DIR",Path(tmp)),patch.object(c.subprocess,"run",side_effect=launch):
                with patch.object(c,"validate_closure_mismatch",return_value={}):
                    with self.assertRaises(c.VerifiedClosureMismatch):c._guarded_bat(cmd,"Q30_full")
                with patch.object(c,"validate_closure_mismatch",side_effect=ValueError("invalid")):
                    with self.assertRaises(c.ProtectedExecutionStop):c._guarded_bat(cmd,"Q30_full")
            with patch.object(c,"AUDIT_DIR",Path(tmp)),patch.object(c.subprocess,"run",return_value=SimpleNamespace(returncode=32)):
                with self.assertRaises(c.ProtectedExecutionStop):c._guarded_bat(cmd,"Q30_full")

    def test_mirror_enomem_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/"kira.log"
            log.write_bytes(b"abc")
            seen=[]
            with patch.object(Path,"open",side_effect=OSError(errno.ENOMEM,"test")):
                self.assertEqual(mirror_chunk(log,0,seen.append),(0,False,True))
            self.assertEqual(mirror_chunk(log,0,seen.append),(3,True,False))
            self.assertEqual(seen,["abc"])
            self.assertEqual(mirror_chunk(log,3,seen.append),(3,False,False))

if __name__=="__main__":unittest.main()
