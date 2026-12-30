"""Lossless formula rendering and receipt gate tests."""
import unittest
from examples import three_loop_q01_register_coefficient_archive as a


class RegisterTests(unittest.TestCase):
    def test_formula_roundtrip_signed_and_fractional(self):
        terms=[[[3,2,1],"-3/2"],[[0,2,1],"7"],[[2,0,0],"1"],[[1,0,0],"-1"]]
        groups=a.grouped(terms)
        lines=[]
        for (b,c),values in groups.items():
            lines+=a.group_formula("n",b,c,values)
        self.assertEqual(a.parse_group_formula(lines,"n"),groups)

    def test_formula_parser_rejects_lost_sign(self):
        lines=a.group_formula("n",0,0,[(2,"3"),(1,"-4")])
        lines=[s.replace("-4","4") for s in lines]
        with self.assertRaises(ValueError):
            a.parse_group_formula(lines,"n")

    def test_invalid_duplicate_and_zero(self):
        for terms in ([[[0,0,0],"1"],[[0,0,0],"2"]], [[[0,0,0],"0"]], [[[-1,0,0],"1"]]):
            with self.assertRaises(ValueError):
                a.grouped(terms)

    def test_receipt_digest_fail_closed(self):
        with self.assertRaises(ValueError):
            a.verified_receipts(b"{}",b"{}",b"",b"",[],{})

    def test_zero_numerator_rendered(self):
        row={"master_number":1,"indices":[0]*12,
             "rational":{"numerator":[],"denominator":[[[0,0,0],"1"]]}}
        self.assertIn("N_{1}=0",a.render_master(row))


if __name__=="__main__":
    unittest.main()
