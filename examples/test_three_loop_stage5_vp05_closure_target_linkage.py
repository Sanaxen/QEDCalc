import unittest
from examples.three_loop_stage5_vp05_closure_target_linkage import key,keys,rows_for_targets,sector
class LinkageTests(unittest.TestCase):
    def test_shape(self):
        k=(1,0,-1,0,0,0,0,0,0,0,0,1)
        self.assertEqual(key("VP05_full[1,0,-1,0,0,0,0,0,0,0,0,1]"),k)
        self.assertEqual(sector(k),2049)
    def test_reject_duplicate(self):
        with self.assertRaises(RuntimeError):keys([(0,)*12,(0,)*12])
    def test_no_sampled_upgrade(self):
        a=(1,)*12;b=(2,)*12;c=(3,)*12;d=(4,)*12
        rows=rows_for_targets({a,b,c,d},{a},{b:["exact"]},{c})
        self.assertEqual([x["direct_evidence_present"] for x in rows],[True,True,False,False])
        self.assertTrue(rows[2]["two_point_diagnostic"])
    def test_reject_wrong_family(self):
        with self.assertRaises(RuntimeError):key("Q01_full[1,0,0,0,0,0,0,0,0,0,0,0]")
