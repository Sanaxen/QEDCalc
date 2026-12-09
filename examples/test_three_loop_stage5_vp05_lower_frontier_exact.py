import unittest
from examples import three_loop_stage5_vp05_lower_frontier_exact as m
class FrontierExactTest(unittest.TestCase):
    def test_seen(self):
        k=list(m.m.BASE);k[4]=-1;k=tuple(k)
        self.assertEqual(m.reasons(k,{k},204,set(),{}),["already_seeded"])
    def test_outside(self):
        k=list(m.m.BASE);k[0]=1;k[4]=-7
        self.assertEqual(m.reasons(tuple(k),set(),204,set(),{}),["outside_subsector","outside_seed_scope"])
    def test_known(self):
        k=tuple(m.m.BASE)
        self.assertEqual(m.reasons(k,set(),204,{k},{k:{k:m.sp.S.One}}),["candidate","known_rule"])
if __name__=="__main__":unittest.main()
