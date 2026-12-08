import unittest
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
        with patch("sys.argv",["shell06","--hours","2","--max-ops","100000000"]), patch.object(b.c,"_controller_lock",return_value=nullcontext()), patch.object(b.c,"_cache_registry_once"), patch.object(b.c,"execution_families",return_value=[b.s.stop.F]), patch.object(b.c,"_load_deferred",return_value={"active":[b.s.stop.F]}), patch.object(b.r,"check_pins") as pins, patch.object(b,"run") as run:
            m.main()
            run.assert_called_once_with(2,100000000,continuation={"root":m.ROOT,"audit_sha":m.AUDIT_SHA})
            self.assertEqual(pins.call_count,2)
