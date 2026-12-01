import unittest
from examples.three_loop_master_basis_sector_pilot import group_targets

class TestSectorPilot(unittest.TestCase):
    def test_group_exact_sector(self):
        a="Q28_full[0,1,-1,1,0,0,0,0,0,0,0,0]"
        b="Q28_full[0,2,0,1,0,0,0,0,0,0,0,0]"
        c="Q28_full[0,1,1,1,0,0,0,0,0,0,0,0]"
        self.assertEqual(group_targets("Q28_full",[a,b,c]),{10:[a,b],14:[c]})
    def test_invalid_targets(self):
        a="Q28_full[0,1,0,0,0,0,0,0,0,0,0,0]"
        for items in ([],[a,a],["Q28_full[1]"],["Q21_full[0,1,0,0,0,0,0,0,0,0,0,0]"],["Q28_full[0,0,0,0,0,0,0,0,0,0,0,0]"]):
            with self.assertRaises(ValueError):
                group_targets("Q28_full",items)
if __name__=="__main__":unittest.main()
