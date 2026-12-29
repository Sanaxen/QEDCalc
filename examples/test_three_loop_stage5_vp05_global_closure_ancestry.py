import unittest
from examples import three_loop_stage5_vp05_global_closure_ancestry as m

class AncestryTests(unittest.TestCase):
    def test_strict_subset(self):
        p={1,2,3};c={1,2}
        row=dict(refinement_candidate=True,new_masters=[],master_count=2)
        self.assertEqual(m.refinement_check(p,c,row),{3})
    def test_reject_extra(self):
        with self.assertRaises(RuntimeError):
            m.refinement_check({1,2},{1,3},dict(refinement_candidate=True,new_masters=[],master_count=2))
    def test_reject_false_receipt(self):
        with self.assertRaises(RuntimeError):
            m.refinement_check({1,2},{1},dict(refinement_candidate=False,new_masters=[],master_count=1))
    def test_exchange(self):
        common=set(range(61));legacy=common|{61,62};canonical=common|{63,64}
        r={61:{63:m.F.one,64:m.F.one},62:{63:m.F.one,64:m.F(2)}}
        self.assertEqual(m.inverse_exchange(legacy,canonical,r),m.F.one)
        r[62]={63:m.F(2),64:m.F(2)}
        with self.assertRaises(RuntimeError):m.inverse_exchange(legacy,canonical,r)

if __name__=="__main__":unittest.main()
