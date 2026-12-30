import unittest
from examples.three_loop_stage5_master_correction_preflight import PINS,validate_rules,basis_row

class CorrectionTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(PINS),9)
        self.assertEqual(sum(n-o for o,n,*_ in PINS.values()),215)
    def test_exact_valid(self):
        self.assertEqual(validate_rules({"T":{"M":"(d-2)/(z+1)"}},{"T"},{"M"}),1)
    def test_missing_target(self):
        with self.assertRaises(ValueError):validate_rules({},{"T"},{"M"})
    def test_external_terminal(self):
        with self.assertRaises(ValueError):validate_rules({"T":{"X":"1"}},{"T"},{"M"})
    def test_float(self):
        with self.assertRaises(ValueError):validate_rules({"T":{"M":"0.1"}},{"T"},{"M"})
    def test_basis_identity(self):
        k="Q20_full[1,0,0,0,0,0,0,0,0,0,0,0]"
        r=basis_row("Q20_full","Q20_final1",[k],["Q20","Q40"],"source")
        self.assertEqual(r["master_count"],1)
        with self.assertRaises(ValueError):basis_row("Q20_full","Q20_final2",[k],["Q20"],"source")
if __name__=="__main__":unittest.main()
