import unittest
from examples import three_loop_stage5_vp05_202203_dot_preflight as f

class DotPreflightTests(unittest.TestCase):
    def test_real_dot_shell(self):
        sh=f.sh
        kernel=sh.m.old.build_kernel(sh.m.old.build_family_spec("VP05_full").propagators)
        self.assertEqual(sh.m.old.digest(kernel),sh.b.f.e.b.c.PIN)
        for sec in (202,203):
            pos=[i for i in range(12) if sec&(1<<i)]
            k=[int(i in pos) for i in range(12)]
            k[pos[0]]+=3
            k=tuple(k)
            self.assertTrue(sh.p.q.scope(k,*f.BOUNDS["d"]))
            self.assertFalse(sh.p.q.scope(k,*f.BASE))
            # Find an actual diagonal IBP coefficient nonzero at both points.
            targets={}
            for ij in sorted(kernel):
                raw=sh.p.q.exact_row(k,kernel[ij],*ij)
                common=set.intersection(*(set(sh.p.field_row(raw,pt)) for pt in sh.p.old.POINTS))
                if k in common:
                    targets={k:1}
                    break
            self.assertTrue(targets)
            lane=f.inspect_lane({},targets,set(),sec,"d",kernel,lambda:None)
            self.assertTrue(lane["search_ready"])
            self.assertGreater(lane["residual_linked_refs"],0)
            self.assertGreater(lane["legal_seed_count"],0)
            for rec in lane["verified"]:
                self.assertEqual(f.degrees(rec["seed"])[2],3)
                self.assertTrue(rec["common_hits"])

if __name__=="__main__":
    unittest.main()
