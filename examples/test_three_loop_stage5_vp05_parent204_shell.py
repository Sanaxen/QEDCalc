import unittest
from examples import three_loop_stage5_vp05_parent204_shell as m
class TestShell(unittest.TestCase):
    def test_scope(self):
        targets=m.pilot_targets()
        self.assertEqual(len(set(targets)),8)
        self.assertTrue(all(m.gap.sector(k)==204 and m.a.degrees(k)==(6,0) for k in targets))
        seeds=m.schedule(targets)
        self.assertTrue(set(targets)<=set(seeds))
        self.assertTrue(all(m.gap.sector(k)==204 and m.a.degrees(k)[0]<=6 and m.a.degrees(k)[1]<=1 for k in seeds))
    def test_substitution(self):
        lower=m.f.scalar(200)
        blocked=list(lower);blocked[0]=-8;blocked=tuple(blocked)
        row={lower:m.sp.Integer(2),blocked:m.sp.Integer(3),m.BASE:m.sp.Integer(4)}
        result,used,unknown=m.sub(row,{200:object()},lambda k:m.sp.Integer(5),{m.BASE,m.f.a.CAND})
        self.assertEqual(result,{m.f.a.CAND:10,blocked:3,m.BASE:4})
        self.assertEqual(unknown,{blocked:(8,0)})
        self.assertEqual(used,{lower:5})
