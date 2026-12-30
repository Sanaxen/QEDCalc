"""Exact denominator-clearing audit tests (no host Kira data needed)."""
import tempfile
from pathlib import Path
import unittest
from examples import three_loop_q01_independent_coefficient_audit as a
from examples import three_loop_q01_exact_replay as r


class IndependentAuditTests(unittest.TestCase):
    def test_identity_different_denominators(self):
        d,m,z = r.SYMBOLS
        factors = [(d,1/(z+1)),(m,1/(d-2)),(-d,1/(z+1)),(z,1/(d-2))]
        terms = [a.raw_product(f) for f in factors]
        result = a.clear_and_compare(terms,r.FIELD.from_sympy((m+z)/(d-2)))
        self.assertTrue(result["exact_equal"])
        self.assertEqual(result["raw_terms"],4)
        self.assertEqual(result["denominator_groups"],1)
        with self.assertRaises(ValueError):
            a.clear_and_compare(terms,r.FIELD.from_sympy((m+z)/(d-2)+1))

    def test_nontrivial_lcm_and_exact_zero(self):
        d,m,z = r.SYMBOLS
        terms = [a.raw_product((1/(d+1),)),a.raw_product((1/((d+1)*(z+1)),))]
        got = a.clear_and_compare(terms,r.FIELD.from_sympy((z+2)/((d+1)*(z+1))))
        self.assertEqual(got["denominator_groups"],2)
        got = a.clear_and_compare([],r.FIELD.zero)
        self.assertEqual(got["raw_terms"],0)

    def test_mismatch_invisible_at_all_three_modular_points(self):
        d,m,z = r.SYMBOLS
        fake = 1
        for p in r.POINTS:
            fake *= d-p[1]
        claimed = r.FIELD.from_sympy(fake)
        r.check_mod(claimed,[0,0,0])
        with self.assertRaises(ValueError):
            a.clear_and_compare([],claimed)

    def test_source_paths_no_combined_resolver(self):
        d,m,z = r.SYMBOLS
        paths = a.path_resolver({"M"}, {"T":((d,"L"),(z,"M"),(m,"Z")),
                       "L":((m,"M"),)}, {"Z"})
        self.assertEqual(paths("T"),(("M",(d,m)),("M",(z,))))
        with self.assertRaises(ValueError):
            paths("missing")
        cycle = a.path_resolver({"M"},{"A":((d,"A"),)},set())
        with self.assertRaises(ValueError):
            cycle("A")

    def test_receipt_resume_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            result={"exact_equal":True,"raw_terms":1}
            self.assertEqual(a.checked_receipt(path,{"i":1},lambda:result),(result,False))
            self.assertEqual(a.checked_receipt(path,{"i":1},lambda:self.fail("recomputed")),(result,True))
            record=a.inv.read_json(path)
            record["result"]["raw_terms"]=2
            r.atomic_json(path,record)
            with self.assertRaises(ValueError):
                a.checked_receipt(path,{"i":1},lambda:result)


if __name__ == "__main__":
    unittest.main()
