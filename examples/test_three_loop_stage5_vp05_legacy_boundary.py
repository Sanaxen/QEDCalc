import unittest
from examples.three_loop_stage5_vp05_legacy_boundary import log_status,compare
class LegacyTests(unittest.TestCase):
    def test_complete(self):self.assertEqual(log_status("Total time: 123"),"HISTORICAL_COMPLETION_MARKER")
    def test_failed(self):self.assertEqual(log_status("Total time: 123\nKilled"),"FAILURE_MARKER")
    def test_partial(self):self.assertEqual(log_status("Number of master integrals: 63"),"NO_COMPLETION_MARKER")
    def test_exchange(self):
        x=compare(["A","C"],["B","C"],["B","C"])
        self.assertFalse(x["manifest_match"])
        self.assertTrue(x["legacy_match"])
        self.assertEqual(x["missing"],["A"])
        self.assertEqual(x["extra"],["B"])
