import unittest
from examples import three_loop_stage5_vp05_remaining_cut_diagnostic as m
from examples import three_loop_stage5_vp05_remaining_lp_invariant_audit as lp


class CutTests(unittest.TestCase):
    def test_cut_lift_not_full_proof(self):
        sec,query=m.query(238);t=next(iter(query))
        master=(0,1,1,1,0,1,1,1,0,0,0,0)
        lower=(0,1,0,1,0,1,1,1,0,0,0,0)
        e=m.Focus(m.prev.POINTS[0],{master},{t})
        row={t:1,master:e.p-2,lower:e.p-3}
        e.insert(m.cut(row,sec),0)
        rec=m.lift(e,query,[row],sec)
        self.assertTrue(rec["candidate_only_cut"])
        self.assertEqual(dict(rec["cut_remainder"]),{master:2})
        self.assertEqual(dict(rec["lower_remainder"]),{lower:3})
        self.assertEqual(rec["weights"],[(0,1)])
        with self.assertRaises((RuntimeError,ValueError,AssertionError)):
            m.cut({(1,0,0,0,0,0,0,0,0,0,0,0):1},sec)

    def test_difference(self):
        sec,query=m.query(237);a,b=m.prev.RESIDUALS[237]
        self.assertEqual(sec,229);self.assertEqual(query,{a:1,b:-1})

    def test_lp_invariant_specialization(self):
        for sec,n in ((229,6),(238,5)):
            result=lp.compute(sec,23,1000037)
            self.assertEqual(result["dimension"],n)
            self.assertFalse(result["concrete_basis_independence_proven"])


if __name__=="__main__":unittest.main()
