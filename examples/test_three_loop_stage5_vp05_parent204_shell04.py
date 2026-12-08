import unittest
from examples import three_loop_stage5_vp05_parent204_shell04 as m

class TestShell04(unittest.TestCase):
    def test_scope(self):
        self.assertTrue(m.eligible(m.s.BASE))
        self.assertTrue(all(m.eligible(k) for k in m.s.pilot_targets()))
        k=list(m.s.BASE);k[0]=-7
        self.assertFalse(m.eligible(tuple(k)))
        k=list(m.s.BASE);k[2]=0
        self.assertFalse(m.eligible(tuple(k)))
    def test_proposals(self):
        k=m.s.BASE
        kernel={(0,0):[(0,[0]*12) for _ in range(12)]}
        self.assertEqual(m.proposals({k:2},set(),kernel),[(k,(0,0))])
        self.assertEqual(m.proposals({k:2},{k},kernel),[])
