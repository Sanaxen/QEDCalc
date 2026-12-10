import unittest
from examples import three_loop_stage5_vp05_202203_rank_expand as m
class ExpandTest(unittest.TestCase):
    def test_host_guard(self):
        v={"private_commit_bytes":200000000,"working_set_bytes":210000000,"system_commit_available_bytes":3*m.GIB}
        m.enforce_host(v)
        for k,value in [("private_commit_bytes",2*m.GIB),("working_set_bytes",2*m.GIB),("system_commit_available_bytes",m.GIB)]:
            with self.assertRaises(m.Cap):m.enforce_host({**v,k:value})
        with self.assertRaises(m.Cap):m.enforce_host({})
    def test_scope(self):
        self.assertEqual(m.AUX_TOTAL_CAP,1000000)
if __name__=="__main__":unittest.main()
