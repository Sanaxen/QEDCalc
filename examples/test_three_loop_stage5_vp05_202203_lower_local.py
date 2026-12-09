import unittest
import ast
import inspect
from unittest.mock import patch
import time
from examples import three_loop_stage5_vp05_202203_lower_local as m
class LowerLocalTest(unittest.TestCase):
    def test_report_not_shadowed(self):
        tree=ast.parse(inspect.getsource(m.run))
        stores=[node for node in ast.walk(tree) if isinstance(node,ast.Name) and node.id=="report" and isinstance(node.ctx,ast.Store)]
        self.assertEqual(len(stores),1,"Loaded identity report must not be overwritten")
    def test_targets(self):
        for sec,k in m.TARGETS.items():
            self.assertEqual(m.cov.sector(k),sec)
            self.assertIn(k,list(m.prior.seed_shell(sec,0,1)))
    def test_guard(self):
        e=m.Trace(1000003,set(),time.monotonic()+60)
        with patch.object(m.p,"MAX_OPS",2):
            e.ops=3
            with self.assertRaises(m.LocalCap):e.guard({})
        self.assertEqual(e.telemetry()["ops"],3)
    def test_shells(self):
        for sec in m.TARGETS:
            for s,d in m.SHELLS:
                keys=list(m.prior.seed_shell(sec,s,d))
                self.assertEqual(len(keys),len(set(keys)))
                self.assertTrue(all(m.cov.sector(k)==sec and m.p.q.scope(k,8,s,d) for k in keys))
if __name__=="__main__":unittest.main()
