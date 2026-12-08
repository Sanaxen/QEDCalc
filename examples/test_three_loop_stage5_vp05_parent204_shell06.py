import unittest
import time
from unittest.mock import patch
from contextlib import nullcontext
from examples import three_loop_stage5_vp05_parent204_shell06 as m

class TestShell06(unittest.TestCase):
    def test_scope(self):
        self.assertNotEqual(m.ROOT,m.base.ROOT)
        keys=list(m.base.shell(4,0))
        self.assertEqual(len(keys),330)
        self.assertEqual(len(set(keys)),330)
        self.assertTrue(all(m.base.eligible(k) and m.base.a.degrees(k)==(4,0) for k in keys))
    def test_entrypoint(self):
        b=m.base
        with patch("sys.argv",["shell06","--hours","2","--max-ops","300000000","--max-terms","1000000"]), patch.object(b.c,"_controller_lock",return_value=nullcontext()), patch.object(b.c,"_cache_registry_once"), patch.object(b.c,"execution_families",return_value=[b.s.stop.F]), patch.object(b.c,"_load_deferred",return_value={"active":[b.s.stop.F]}), patch.object(b.r,"check_pins") as pins, patch.object(b,"run") as run:
            m.main()
            run.assert_called_once_with(2,300000000,continuation={"root":m.ROOT,"audit_sha":m.AUDIT_SHA,"checkpoint_sha":m.CHECKPOINT_SHA,"max_terms":1000000,"telemetry":True})
            self.assertEqual(pins.call_count,2)

    def test_local_pivot_budget(self):
        b=m.base
        e=b.Measured(1000003,{b.s.BASE},time.monotonic()+10,max_ops=300000000,max_terms=1000000)
        e.terms=500001
        with patch.object(b.f.e.b.a,"memory"):
            e.guard({})
        self.assertEqual(b.p.MAX_TERMS,500000)
        e.terms=1000001
        with self.assertRaisesRegex(RuntimeError,"Parent modular cap"):
            e.guard({})
        with self.assertRaises(ValueError):
            b.Measured(1000003,set(),time.monotonic()+10,max_terms=1000001)
    def test_memory_telemetry(self):
        result=m.base.process_memory()
        self.assertIn("source",result)
        if result["source"] in ("windows_psapi","proc_status"):
            self.assertGreater(result["rss_bytes"],0)
            self.assertGreaterEqual(result["peak_rss_bytes"],result["rss_bytes"])
