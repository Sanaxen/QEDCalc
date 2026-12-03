import unittest
from unittest.mock import patch
from types import SimpleNamespace
from examples import three_loop_master_basis_guard_launch as guard
from examples.three_loop_master_basis_guard_launch import resource_reason,GB

class TestHostResourcePolicy(unittest.TestCase):
    def test_combined_usage(self):
        self.assertIsNone(resource_reason(250*GB,3*GB,0))
        self.assertIsNone(resource_reason(60*GB,10*GB,39*GB))
        self.assertIsNone(resource_reason(250*GB,10*GB,40*GB))
        self.assertIsNone(resource_reason(50*GB,10*GB,100*GB))
    def test_disk(self):
        self.assertEqual(resource_reason(50*GB-1,10*GB,100*GB),"disk reserve")
    def test_commit_not_stop_parameter(self):
        self.assertIsNone(resource_reason(250*GB,0,0))

    def test_sample_without_subprocess(self):
        with patch.object(guard.subprocess,"check_output",side_effect=AssertionError("unexpected subprocess")), patch.object(guard.shutil,"disk_usage",return_value=SimpleNamespace(free=80*GB)), patch.object(guard,"system_memory",side_effect=OSError("advisory counter unavailable")):
            data=guard.host_sample("project",("project","system"))
            self.assertIsNone(data["reason"])
            self.assertEqual(data["free_bytes"],80*GB)
            self.assertEqual(data["memory_sample_error"],"OSError")
            self.assertIsNone(data["pagefile_used_bytes"])

    def test_disk_stop_independent_of_memory(self):
        with patch.object(guard.shutil,"disk_usage",return_value=SimpleNamespace(free=50*GB-1)), patch.object(guard,"system_memory",side_effect=RuntimeError("unavailable")):
            self.assertEqual(guard.host_sample("project",("project",))["reason"],"disk reserve")
        with patch.object(guard.shutil,"disk_usage",side_effect=OSError("disk inaccessible")):
            with self.assertRaises(OSError):
                guard.host_sample("project",("project",))

if __name__=="__main__":unittest.main()
