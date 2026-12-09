import unittest
from examples import three_loop_stage5_vp05_lower_residual_exact as m
class ResidualExactTest(unittest.TestCase):
    def test_count(self):
        k=list(m.m.BASE);k[4]=-1;k=tuple(k)
        checks=[[{"remainder":[[list(k),1],[list(m.m.BASE),2]]}],[{"remainder":[[list(k),3]]}]]
        self.assertEqual(dict(m.residual_count(checks,{m.m.BASE})),{k:2})
    def test_proposals(self):
        props=m.m.old.build_family_spec("VP05_full").propagators
        kernel=m.m.old.build_kernel(props)
        k=list(m.m.BASE);k[4]=-1;k=tuple(k)
        out=m.proposals({k:2},set(),204,kernel)
        self.assertTrue(out)
        self.assertLessEqual(len(out),192)
        self.assertTrue(all(m.p.q.scope(x,8,6,2) and m.cov.sector(x)&204==m.cov.sector(x) for x,ij in out))
        self.assertFalse(set(x for x,ij in m.proposals({k:2},{x for x,ij in out},204,kernel))&{x for x,ij in out})
if __name__=="__main__":unittest.main()
