import unittest,time
from unittest.mock import patch
from examples import three_loop_stage5_vp05_parent204_shell07 as m
class TestShell07(unittest.TestCase):
    def test_roundtrip(self):
        b=m.b;k=next(b.shell(1,0));c={b.s.BASE}
        with patch.object(b.f.e.b.a,"memory"):
            e=b.Measured(1000003,c,time.monotonic()+10)
            e.insert_source({k:1,b.s.BASE:2},0)
            data=m.pack(e)
            restored=m.restore(data,c,time.monotonic()+10,1)
            self.assertEqual(m.pack(restored),data)
            self.assertEqual(restored.target(k),e.target(k))
            data["terms"]+=1
            with self.assertRaisesRegex(ValueError,"Pivot totals"):
                m.restore(data,c,time.monotonic()+10,1)
