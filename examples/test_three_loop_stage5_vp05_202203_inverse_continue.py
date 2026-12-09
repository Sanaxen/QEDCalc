import unittest,time
from examples import three_loop_stage5_vp05_202203_inverse_continue as m
class ContinueTest(unittest.TestCase):
    def test_probe_accounting(self):
        k=(0,1,0,1,0,0,1,2,0,0,0,0)
        j=(0,1,0,1,0,0,1,1,0,0,0,0)
        e=m.Engine(1000003,{j},time.monotonic()+10)
        e.insert({k:1,j:2})
        before=e.ops; piv={x:dict(y) for x,y in e.piv.items()}
        self.assertEqual(e.probe({k:1}),{j:1000001})
        self.assertEqual(e.ops,before)
        self.assertEqual(e.probe_ops,2)
        self.assertEqual(e.piv,piv)
        self.assertFalse(e.probing)
        e.target(k)
        self.assertGreater(e.ops,before)
    def test_probe_cap(self):
        e=m.Engine(1000003,set(),time.monotonic()+10)
        e.probe_ops=m.PROBE_CAP+1
        with self.assertRaises(m.Cap):e.probe({(1,)*12:1})
        self.assertFalse(e.probing)
if __name__=="__main__":unittest.main()
