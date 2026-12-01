import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from examples import three_loop_master_basis_sector_rescue as rescue
from examples import three_loop_master_basis_batch_controller as controller

class TestSectorRescue(unittest.TestCase):
    def test_nonclosure_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(rescue,"ROOT",root):
                self.assertIsNone(rescue.scope("Q28_full",root/"output"/"kira_q28_full_masters_r7s3d0"))
                with self.assertRaises(RuntimeError):
                    rescue.scope("Q28_full",root/"outside")
    def test_invalid_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            project=root/"output"/"kira_q28_full_masters_candidate_closure_r7s3d0_r8s3d1"
            project.mkdir(parents=True)
            (project/"standard_guard_exit.json").write_text('{"success":false,"reason":"disk_stop","kira_returncode":-15}',encoding="utf-8")
            with patch.object(rescue,"ROOT",root):
                with self.assertRaises(RuntimeError):
                    rescue.scope("Q28_full",project)
    def test_stop_preserves_project(self):
        p=Path("example")
        self.assertEqual(controller.VerifiedGuardStop("ram_stop",p).project,p)
        self.assertIsNone(controller.VerifiedGuardStop("test").project)

if __name__=="__main__":unittest.main()
