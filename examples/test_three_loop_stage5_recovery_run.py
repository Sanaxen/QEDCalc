import tempfile
import unittest
from pathlib import Path
from examples.three_loop_stage5_recovery_run import archive_path,verify_inputs,check_pins,pinned_project_inputs,INPUTS,RUN_ID
from examples.three_loop_stage4_promotion_review import digest

class RecoveryRunTests(unittest.TestCase):
    def test_archive_sibling(self):
        p=Path("output/kira_q21_full")
        a=archive_path(p)
        self.assertEqual(a.parent,p.parent)
        self.assertEqual(a.name,RUN_ID+"_"+p.name)
    def test_input_pin_scope(self):
        p=Path("output/test")
        pins={str(p/f):"abc" for f in INPUTS[:-1]}
        self.assertEqual(set(pinned_project_inputs(p,pins)),set(INPUTS[:-1]))
        pins.pop(str(p/INPUTS[0]))
        with self.assertRaises(ValueError):
            pinned_project_inputs(p,pins)
    def test_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()
            f=p/"jobs.yaml"
            f.write_text("original")
            h=digest(f)
            verify_inputs(p,{"jobs.yaml":h})
            check_pins({str(f):h})
            f.write_text("modified")
            with self.assertRaises(ValueError):
                verify_inputs(p,{"jobs.yaml":h})
            with self.assertRaises(ValueError):
                check_pins({str(f):h})
