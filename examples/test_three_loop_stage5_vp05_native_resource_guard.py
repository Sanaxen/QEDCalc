import unittest
from examples.three_loop_stage5_vp05_native_resource_guard import reason
class GuardTests(unittest.TestCase):
    def test_low_ram_not_stop(self):
        self.assertIsNone(reason({"commit_available":3*1024**3,"physical_available":0},51_000_000_000,0,43200))
    def test_commit(self):
        self.assertEqual(reason({"commit_available":1024**3},51_000_000_000,0,43200),"commit_reserve")
    def test_disk(self):
        self.assertEqual(reason({"commit_available":3*1024**3},49_000_000_000,0,43200),"disk_reserve")
    def test_time(self):
        self.assertEqual(reason({"commit_available":3*1024**3},51_000_000_000,43200,43200),"time_ceiling")
