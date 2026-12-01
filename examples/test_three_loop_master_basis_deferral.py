"""Offline regression tests for explicit family deferral and atomic persistence."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from examples import three_loop_master_basis_batch_controller as ctrl
from three_loop import master_basis_batch as batch


class TestDeferral(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        for obj,key,value in (
            (ctrl,"DEFERRED_PATH",root/"deferred.json"),
            (ctrl,"CONTROL_LOCK",root/"controller.lock"),
            (ctrl,"AUDIT_DIR",root),
            (batch,"CHECKPOINT",root/"checkpoint.json"),
            (batch,"AUDIT_DIR",root),
            (ctrl,"execution_families",lambda:("VP05_full","Q03_full","Q08_full")),
            (ctrl,"_family_is_ready",lambda f:False),
            (ctrl.master_basis_api,"build_family_spec",lambda f:SimpleNamespace(diagrams=[f])),
        ):
            p=patch.object(obj,key,value);p.start();self.addCleanup(p.stop)

    def test_defer_release_and_limit(self):
        ctrl._change_deferral("VP05_full","resource limit")
        self.assertEqual(ctrl._select_families(None,1),(["Q03_full"],1))
        self.assertEqual(ctrl._auto_resume_family(),"Q03_full")
        self.assertEqual(ctrl._show_deferred(),1)
        ctrl._change_deferral("VP05_full","do not overwrite original")
        self.assertEqual(len(ctrl._load_deferred()["history"]),1)
        ctrl._change_deferral("VP05_full",None)
        self.assertEqual(ctrl._auto_resume_family(),"VP05_full")
        self.assertEqual(len(ctrl._load_deferred()["history"]),2)

    def test_no_runnable_is_not_success(self):
        for family in ctrl.execution_families():
            ctrl._change_deferral(family,"test")
        self.assertEqual(ctrl.run_batch(None,None,resume_mode=True),30)

    def test_unknown_and_empty_reason(self):
        with self.assertRaises(ValueError):
            ctrl._change_deferral("unknown","test")
        with self.assertRaises(ValueError):
            ctrl._change_deferral("VP05_full"," ")

    def test_corrupt_ledger(self):
        ctrl.DEFERRED_PATH.write_text("{",encoding="utf-8")
        with self.assertRaises(RuntimeError):
            ctrl._load_deferred()

    def test_lock(self):
        with ctrl._controller_lock():
            with self.assertRaises(FileExistsError):
                with ctrl._controller_lock():
                    self.fail("Concurrent controller")
        self.assertFalse(ctrl.CONTROL_LOCK.exists())

    def test_atomic_checkpoint(self):
        original={"schema_version":1,"steps":{"x":{"status":"pass"}}}
        batch.save_checkpoint(original)
        with patch.object(batch.os,"replace",side_effect=OSError("simulated")):
            with self.assertRaises(OSError):
                batch.save_checkpoint({"steps":{}})
        self.assertEqual(batch.load_checkpoint(),original)
        batch.CHECKPOINT.write_text("{",encoding="utf-8")
        with self.assertRaises(RuntimeError):
            batch.load_checkpoint()

if __name__=="__main__":
    unittest.main()
