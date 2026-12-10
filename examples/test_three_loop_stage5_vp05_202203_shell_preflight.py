import unittest
from examples import three_loop_stage5_vp05_202203_shell_preflight as f

class PreflightTests(unittest.TestCase):
    def test_real_scope_and_kernel(self):
        sh=f.sh
        kernel=sh.m.old.build_kernel(sh.m.old.build_family_spec("VP05_full").propagators)
        self.assertEqual(sh.m.old.digest(kernel),sh.b.f.e.b.c.PIN)
        for sec in (202,203):
            self.assertEqual(f.envelope_count(sec,f.BASE),f.envelope_count(sec,f.BOUNDS["r"]))
            pos=[i for i in range(12) if sec&(1<<i)]
            neg=next(i for i in range(12) if i not in pos)
            k=[int(i in pos) for i in range(12)]
            k[neg]=-7
            k=tuple(k)
            self.assertTrue(sh.p.q.scope(k,*f.BOUNDS["s"]))
            self.assertFalse(sh.p.q.scope(k,*f.BASE))
            raw=next((sh.p.q.exact_row(k,kernel[ij],*ij) for ij in sorted(kernel) if sh.p.q.exact_row(k,kernel[ij],*ij)),None)
            self.assertTrue(raw)
            targets={t:1 for t in raw if sh.cov.sector(t)==sec}
            self.assertTrue(targets)
            lane=f.inspect_lane(targets,{},set(),sec,"s",kernel,lambda:None)
            self.assertTrue(lane["search_ready"])
            self.assertGreater(lane["legal_seed_count"],0)
    def test_empty_frontier(self):
        sh=f.sh
        kernel=sh.m.old.build_kernel(sh.m.old.build_family_spec("VP05_full").propagators)
        lane=f.inspect_lane({}, {},set(),202,"r",kernel,lambda:None)
        self.assertFalse(lane["search_ready"])
        self.assertEqual(lane["legal_seed_count"],0)
        self.assertEqual(lane["verified"],[])

if __name__=="__main__":
    unittest.main()
