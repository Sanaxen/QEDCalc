import unittest
from examples.three_loop_master_basis_guard_launch import resource_reason,GB

class TestHostResourcePolicy(unittest.TestCase):
    def test_combined_usage(self):
        self.assertIsNone(resource_reason(250*GB,3*GB,0))
        self.assertIsNone(resource_reason(50*GB,10*GB,39*GB))
        self.assertEqual(resource_reason(250*GB,10*GB,40*GB),"combined pagefile and WSL swap limit")
        self.assertEqual(resource_reason(250*GB,50*GB,0),"combined pagefile and WSL swap limit")
    def test_disk(self):
        self.assertEqual(resource_reason(50*GB-1,0,0),"disk reserve")
    def test_commit_not_stop_parameter(self):
        self.assertIsNone(resource_reason(250*GB,0,0))

if __name__=="__main__":unittest.main()
