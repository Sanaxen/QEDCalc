import unittest
from unittest.mock import patch
from examples import three_loop_stage5_vp05_parent204_shell09 as m

class TestShell09(unittest.TestCase):
    def test_score(self):
        b=m.b
        k,l=list(b.shell(5,0))[:2]
        c={b.s.BASE}
        with patch.object(b.f.e.b.c,"key",side_effect=lambda x:x):
            self.assertIsNone(m.score([{k:1},{b.s.BASE:1}],c,{k:2}))
            self.assertEqual(m.score([{k:1,b.s.BASE:2},{k:3}],c,{k:2}),(2,1,0,4))
            self.assertLess(m.score([{k:1,l:2},{k:3,l:1}],c,{k:2}), (2,1,0,4))
    def test_selection_diversity(self):
        b=m.b
        k,l,n=list(b.shell(5,0))[:3]
        ranked=[((2,1,0,4),k,(0,0),[k]),((2,1,0,3),l,(0,0),[k]),((1,1,0,2),n,(0,0),[l])]
        self.assertEqual([x[0] for x in m.select(ranked,2)],[k,n])
    def test_proposals(self):
        b=m.b
        k,l,n=list(b.shell(5,0))[:3]
        with patch.object(b.inv,"inverse_seeds",return_value={k:{(0,0)},l:{(0,1)},n:{(1,0)}}):
            result=m.proposals({k:2,l:2},{k},{},limit=2)
            self.assertEqual(len(result),2)
            self.assertEqual({ex for ex,_ in result},{l,n})
        self.assertEqual(m.proposals({},set(),{}),[])
    def test_bounds(self):
        self.assertEqual(m.ROUNDS*m.PROBES,512)
        self.assertEqual(m.ROUNDS*m.BATCH,32)
        self.assertNotEqual(m.ROOT,m.prior.ROOT)
