import unittest
from examples import three_loop_stage5_vp05_remaining_factorized_leaf as leaf
from examples import three_loop_stage5_vp05_remaining_factorized_leaf_bridge as m

def scalar(s):return tuple(int(bool(s&1<<i)) for i in range(12))

class LeafTests(unittest.TestCase):
    def test_scalar_normalizations_and_classification(self):
        self.assertEqual(leaf.reduce(scalar(73)),{leaf.M73:1})
        for sec in (78,142,198):self.assertEqual(leaf.reduce(scalar(sec)),{leaf.M78:1})
        for sec in (172,232):self.assertEqual(leaf.reduce(scalar(sec)),{leaf.M73:(leaf.d-2)/(2*leaf.d-6)})
        self.assertEqual(leaf.reduce(scalar(225)),{})
        for sec in (228,236):self.assertIsNone(leaf.reduce(scalar(sec)))

    def test_independent_exact_ibp(self):
        for sec in (73,78,142,172,198,225,232):
            for ij in leaf.independent_kernel():
                self.assertTrue(leaf.verify_ibp(scalar(sec),ij))

    def test_dotted_numerator_exact_ibp(self):
        seeds=[(0,1,2,1,0,0,-1,3,0,0,0,0),
               (-1,0,3,1,0,1,-1,2,0,0,0,0),
               (0,1,2,0,-1,0,2,2,0,-1,0,0),
               (-2,0,0,1,0,1,3,2,0,0,0,0)]
        for k in seeds:
            for ij in ((0,0),(1,3),(2,4)):
                self.assertTrue(leaf.verify_ibp(k,ij))

    def test_analytic_candidate_protection(self):
        p=m.POINTS[0][0]
        masters={leaf.M73,leaf.M78}
        row={scalar(225):7,scalar(142):8,leaf.M78:9,scalar(236):10}
        self.assertEqual(m.analytic_project(row,0,masters),{leaf.M78:17,scalar(236):10})
        self.assertEqual(m.analytic_project({scalar(225):7},0,masters),{})

if __name__=="__main__":unittest.main()
