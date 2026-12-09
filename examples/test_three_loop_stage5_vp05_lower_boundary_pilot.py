import unittest
from examples import three_loop_stage5_vp05_lower_boundary_pilot as m
class PilotTest(unittest.TestCase):
    def test_schedule(self):
        for sec in m.SECTORS:
            seeds=m.schedule(sec,[])
            self.assertTrue(all(m.cov.sector(k)==sec and m.p.q.scope(k,8,6,2) for k in seeds))
            self.assertEqual(len(seeds),1+2*(12-sec.bit_count())+sec.bit_count())
    def test_substitution(self):
        k=m.m.BASE;j=m.m.MASTER
        x=list(k);x[4]=-1;x=tuple(x)
        row,used=m.substitute({x:m.sp.S.One,j:-m.sp.S.One},{x:{j:m.sp.S.One}})
        self.assertEqual(row,{})
        self.assertEqual(used,{x})
    def test_unknown_preserved(self):
        k=m.m.BASE
        self.assertEqual(m.substitute({k:m.sp.S.One},{})[0],{k:m.sp.S.One})
if __name__=="__main__":unittest.main()
