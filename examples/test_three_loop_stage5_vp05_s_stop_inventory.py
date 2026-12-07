import unittest
from examples import three_loop_stage5_vp05_s_stop_inventory as m

class TestStopInventory(unittest.TestCase):
    def test_sector(self):
        self.assertEqual(m.sector("VP05_full[0,1,0,1,-1,-1,1,1,0,0,0,0]"),202)
    def test_receipt(self):
        q=dict(reason="host_stop",success=False,kira_returncode=-15,elapsed_s=17038.350173715,mirror_failures=0)
        m.verify_stop(q)
        for key,val in [("success",True),("reason","time_stop"),("kira_returncode",0)]:
            with self.subTest(key=key):
                with self.assertRaises((RuntimeError,ValueError,AssertionError)):
                    m.verify_stop(dict(q,**{key:val}))
    def test_inventory(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"tmp").mkdir();(p/"tmp"/"x").write_bytes(b"abc")
            self.assertEqual(m.inventory(p)["logical_bytes_by_top_level"],{"tmp":3})
