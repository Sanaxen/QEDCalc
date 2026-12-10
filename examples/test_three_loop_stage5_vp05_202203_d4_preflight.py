import unittest
from examples import three_loop_stage5_vp05_202203_d4_preflight as f

class D4PreflightTests(unittest.TestCase):
    def test_real_kernel_inventory(self):
        sh=f.sh
        kernel=sh.m.old.build_kernel(sh.m.old.build_family_spec("VP05_full").propagators)
        self.assertEqual(sh.m.old.digest(kernel),sh.b.f.e.b.c.PIN)
        for k in f.TARGETS:
            self.assertEqual(f.d.degrees(k),(9,2,4))
            self.assertEqual(sh.cov.sector(k),203)
            self.assertTrue(sh.p.q.scope(k,*f.BOUNDS))
            self.assertFalse(sh.p.q.scope(k,*f.BASE))
        a=f.inspect(kernel,set(),lambda:None)
        self.assertEqual(a["exact_checked"],a["unique_refs"])
        self.assertEqual({tuple(k) for k in a["new_shell_target_coverage"]},f.TARGETS)
        self.assertTrue(a["search_ready"])
        refs={(tuple(x["seed"]),tuple(x["operator"])) for name in ("new_shell_verified","old_scope_verified") for x in a[name]}
        self.assertTrue(refs)
        b=f.inspect(kernel,refs,lambda:None)
        self.assertFalse(b["new_shell_verified"])
        self.assertFalse(b["old_scope_verified"])

if __name__=="__main__":
    unittest.main()
