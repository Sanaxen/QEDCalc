import unittest
from unittest.mock import patch
from examples import three_loop_stage5_vp05_parent204_shell08 as m

class TestShell08(unittest.TestCase):
    def test_proposal_scope_and_dedup(self):
        b=m.b
        k=list(b.shell(5,0))[0]
        other=list(b.shell(5,0))[1]
        dotted=list(b.shell(5,1))[0]
        high=list(b.shell(6,0))[0]
        low=list(b.shell(4,0))[0]
        with patch.object(b.inv,"inverse_seeds",return_value={x:set() for x in (k,other,dotted,high,low)}):
            self.assertEqual(m.propose({k:2},{k},{},0),[other,high])
            self.assertEqual(m.propose({k:2},{k},{},1),[dotted])
            self.assertEqual(m.propose({k:2},{k},{},0,limit=1),[other])
    def test_empty(self):
        self.assertEqual(m.propose({},set(),{},0),[])
    def test_output_scope(self):
        self.assertNotEqual(m.ROOT,m.prior.ROOT)
        self.assertLessEqual(m.MAX_ROUNDS*m.BATCH,32)
