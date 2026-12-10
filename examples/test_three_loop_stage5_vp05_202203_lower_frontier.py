import unittest
from examples import three_loop_stage5_vp05_202203_lower_frontier as f
class LowerFrontierTests(unittest.TestCase):
    def test_sector_and_degree(self):
        k=(1,1,-2,1,0,0,2,0,0,0,0,0)
        self.assertEqual(f.sector(k),75)
        self.assertEqual(f.degree(k),(5,2,1))
        self.assertEqual(sum(f.SECTORS.values()),393)
    def test_real_kernel_inventory(self):
        j=f.j
        kernel=j.m.old.build_kernel(j.m.old.build_family_spec("VP05_full").propagators)
        self.assertEqual(j.m.old.digest(kernel),j.b.f.e.b.c.PIN)
        k=tuple(int(bool(201&(1<<i))) for i in range(12))
        a=f.inventory([k],kernel,set(),lambda:None)
        self.assertTrue(a["verified"])
        for x in a["verified"]:
            self.assertEqual(f.sector(x["seed"]),201)
            self.assertIn(list(k),x["hits"])
        seen={(tuple(x["seed"]),tuple(x["operator"])) for x in a["verified"]}
        b=f.inventory([k],kernel,seen,lambda:None)
        self.assertFalse(seen&{(tuple(x["seed"]),tuple(x["operator"])) for x in b["verified"]})
if __name__=="__main__":
    unittest.main()
