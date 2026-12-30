import unittest
from examples.three_loop_stage5_legacy_evidence_review import completed_log, reported_masters
from examples.three_loop_stage5_legacy_residual_union import SETTINGS, plan

class ResidualTests(unittest.TestCase):
    def test_log(self):
        self.assertTrue(completed_log("Total time: 1"))
        self.assertFalse(completed_log("Total time: 1\nValidation failed: x"))
        self.assertFalse(completed_log("Started"))
    def test_master_log(self):
        k="Q02_full[1,0,0,0,0,0,0,0,0,0,0,0]"
        self.assertEqual(reported_masters("This requested integral is a master integral: "+k,"Q02_full"),{k})
    def test_scope(self):
        self.assertEqual(SETTINGS["Q01"][:2],(60,78))
        self.assertEqual(SETTINGS["Q02"][:2],(17,14))
        with self.assertRaises((ValueError,KeyError)):plan({},"Q02")
