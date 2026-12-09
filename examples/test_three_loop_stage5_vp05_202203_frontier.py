import unittest
from examples import three_loop_stage5_vp05_202203_frontier as m
class Frontier202203Test(unittest.TestCase):
    def test_shell(self):
        for sec,n in ((202,15),(203,21)):
            keys=list(m.seed_shell(sec,0,2))
            self.assertEqual(len(keys),n)
            self.assertEqual(len(set(keys)),n)
            self.assertTrue(all(m.cov.sector(k)==sec and m.p.q.scope(k,8,0,2) for k in keys))
    def test_numerator(self):
        for sec,n in ((202,45),(203,48)):
            keys=list(m.seed_shell(sec,1,1))
            self.assertEqual(len(keys),n)
            self.assertTrue(all(m.cov.sector(k)==sec and m.p.q.scope(k,8,1,1) for k in keys))
if __name__=="__main__":unittest.main()
