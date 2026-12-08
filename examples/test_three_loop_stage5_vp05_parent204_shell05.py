import unittest
import time
from examples import three_loop_stage5_vp05_parent204_shell05 as m

class TestShell05(unittest.TestCase):
    def test_counts(self):
        for d,n in enumerate((1,8,36,120,330)):
            for dots,mult in ((0,1),(1,4)):
                keys=list(m.shell(d,dots))
                self.assertEqual(len(keys),n*mult)
                self.assertEqual(len(set(keys)),len(keys))
                self.assertTrue(all(m.eligible(k) and m.a.degrees(k)==(d,dots) for k in keys))
    def test_metrics(self):
        e=m.Measured(1000003,{m.s.BASE},time.monotonic()+10)
        k=next(m.shell(1,0))
        e.insert_source({k:1,m.s.BASE:2},0)
        self.assertEqual(e.metrics()["rank"],1)
        self.assertEqual(e.metrics()["peak_fill"],2)
        self.assertTrue(e.target(k)["candidate_only"])

    def test_local_operation_cap(self):
        e=m.Measured(1000003,{m.s.BASE},time.monotonic()+10,max_ops=30000000)
        e.ops=3000001
        e.guard({})
        self.assertEqual(m.p.MAX_OPS,3000000)
        e.ops=30000001
        with self.assertRaisesRegex(RuntimeError,"Parent modular cap"):
            e.guard({})
        e.ops=0
        with self.assertRaisesRegex(RuntimeError,"Parent modular cap"):
            e.guard(dict.fromkeys(range(m.p.MAX_FILL+1),1))
        e.terms=m.p.MAX_TERMS+1
        with self.assertRaisesRegex(RuntimeError,"Parent modular cap"):
            e.guard({})
    def test_phase_and_inventory(self):
        k=next(m.shell(1,0))
        e=m.Measured(1000003,{m.s.BASE},time.monotonic()+10)
        e.insert_source({k:1,m.s.BASE:2},0)
        e.phase="target"
        t=e.target(k)
        self.assertEqual(e.phase_ops["target"],2)
        self.assertEqual(m.low_inventory([[t],[t]],{m.s.BASE})["by_degree"]["1"],1)
        self.assertEqual(m.low_inventory([[t],[{**t,"candidate_only":False}]],{m.s.BASE})["ready_both"],0)
