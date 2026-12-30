import tempfile
import unittest
from pathlib import Path
from examples.three_loop_stage5_vp03_inventory import classify, describe, log_status

class InventoryTests(unittest.TestCase):
    def test_complexity(self):
        self.assertEqual(describe("VP03_full[2,-3,0,1]", 4, 9),
                         {"integral":"VP03_full[2,-3,0,1]","sector":9,"r":3,
                          "s":3,"d":1,"physical_subsector":True})

    def test_aux_positive(self):
        self.assertFalse(describe("VP03_full[1,1]",2,1)["physical_subsector"])

    def test_wrong_length(self):
        with self.assertRaises(ValueError):
            describe("VP03_full[1,2]",3,7)

    def test_wrong_family(self):
        with self.assertRaises(ValueError):
            describe("VP05_full[1,2]",2,3)

    def test_classification(self):
        base = {f"VP03_full[1,-{i}]" for i in range(1,18)}
        wide = base | {f"VP03_full[1,-{i}]" for i in range(18,38)}
        sets = {"r8s3d0":base,"r7s4d0":wide,"r7s3d1":base}
        rows, extra, groups = classify(base,sets,2,1)
        self.assertEqual([r["count"] for r in rows],[17,37,17])
        self.assertEqual(len(extra),20)
        self.assertEqual(sum(g["count"] for g in groups),20)
        sets["r7s4d0"] = (wide - {next(iter(base))}) | {"VP03_full[1,-99]"}
        with self.assertRaises(ValueError):
            classify(base,sets,2,1)

    def test_log_markers(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"kira.log"
            p.write_text("Total time: 10s\n")
            self.assertTrue(log_status(p)["completion_marker_only"])
            p.write_text("Total time: 10s\nSegmentation fault\n")
            self.assertFalse(log_status(p)["completion_marker_only"])
            p.write_text("running\n")
            self.assertFalse(log_status(p)["completion_marker_only"])
