import unittest
from examples import three_loop_stage5_vp05_sec228_massless as m
class MasslessTest(unittest.TestCase):
    def test_scalar(self):
        s=m.seeds(0,2)
        self.assertEqual(len(s),15)
        self.assertIn(m.TARGET,s)
        self.assertTrue(all(m.cov.sector(k)==228 and m.p.q.scope(k,8,0,2) for k in s))
    def test_numerator(self):
        s=m.seeds(1,3)
        self.assertEqual(len(s),315)
        self.assertTrue(set(m.seeds(1,2))<=set(s))
        self.assertTrue(all(m.cov.sector(k)==228 and m.p.q.scope(k,8,1,3) for k in s))
if __name__=="__main__":unittest.main()
