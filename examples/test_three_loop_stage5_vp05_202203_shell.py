import unittest
from types import SimpleNamespace
from examples import three_loop_stage5_vp05_202203_shell as m
class ShellTest(unittest.TestCase):
    def test_score(self):
        a=[SimpleNamespace(piv={(2,):{}})]*2
        self.assertLess(m.cancellation_score([{(2,):1}]*2,a,{},set()),m.cancellation_score([{(3,):1}]*2,a,{},set()))
    def test_guard(self):
        v={"private_commit_bytes":200000000,"working_set_bytes":210000000,"system_commit_available_bytes":3*m.GIB}
        m.enforce_host(v)
        with self.assertRaises(m.Cap):m.enforce_host({**v,"private_commit_bytes":2*m.GIB})
    def test_cached_host(self):
        if m.os.name!="nt":self.skipTest("Windows only")
        self.assertIs(m.windows_counters(),m.windows_counters())
        self.assertGreater(m.host_sample()["working_set_bytes"],0)
if __name__=="__main__":unittest.main()
