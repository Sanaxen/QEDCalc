import unittest
from examples.three_loop_stage5_vp05_205_expansion import *
M=CANDIDATE
T=(2,)+M[1:]
L=(1,0,0,1,0,0,1,0,0,0,0,0)
N=(3,)+M[1:]


class Tests(unittest.TestCase):
    def test_seed_scope(self):
        for r,s,n in ((6,1,48),(6,2,216),(6,3,720),(7,3,2520)):
            keys=list(seeds(r,s))
            self.assertEqual(len(set(keys)),n)
            self.assertTrue(all(sector(k)==205 and sum(max(v,0) for v in k)<=r
                                and sum(max(-v,0) for v in k)<=s for k in keys))

    def test_lower_carried(self):
        e=Screen(POINTS[0],{T,M},{M})
        e.insert({T:F.one,L:-F.one})
        self.assertEqual(e.normal(T),{L:1})
        self.assertEqual(e.report()["top_resolved"],1)
        self.assertEqual(e.report()["candidate_only"],0)
        e.insert({L:F.one,M:-F.one})
        self.assertEqual(e.report()["candidate_only"],1)

    def test_top_residual(self):
        e=Screen(POINTS[0],{T,M},{M})
        e.insert({N:F.one,T:-F.one})
        self.assertEqual(e.report()["top_resolved"],0)
        e.insert({N:F.one,L:-F.one})
        self.assertEqual(e.normal(T),{L:1})

    def test_relation(self):
        e=Screen(POINTS[0],{T,M},{M})
        self.assertFalse(e.insert({M:F.one}))
        self.assertEqual(e.relations,1)
        self.assertNotIn(M,e.piv)
