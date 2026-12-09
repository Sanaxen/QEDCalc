import unittest
from examples import three_loop_stage5_vp05_lower_residual as m
class ResidualTest(unittest.TestCase):
    def test_neighbors(self):
        k=tuple(m.m.BASE)
        out=m.neighbors({k},{k},204)
        self.assertTrue(out)
        self.assertTrue(all(x!=k and m.cov.sector(x)&204==m.cov.sector(x) and m.p.q.scope(x,8,6,2) for x in out))
        self.assertEqual(m.neighbors({k},set(out)|{k},204),[])
    def test_distance(self):
        k=tuple(m.m.BASE)
        self.assertTrue(all(sum(abs(a-b) for a,b in zip(k,x))==1 for x in m.neighbors({k},set(),204)))
if __name__=="__main__":unittest.main()
