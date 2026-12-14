import unittest
from examples.three_loop_stage5_vp05_203_fermat_row_benchmark import extract,parse,F

class FermatRowTests(unittest.TestCase):
    def test_wrapped_implicit_products(self):
        s=">\n987654321000\n>\n(12" + chr(96) + "\n34d^2+2(d+1)z)/(d-1)\n>\n987654321001\n"
        actual=parse(extract(s,1)[0])
        d,z=F.gens
        self.assertEqual(actual,(1234*d*d+2*(d+1)*z)/(d-1))
    def test_missing_and_duplicate_markers(self):
        with self.assertRaises(ValueError):extract("987654321000\n1",1)
        with self.assertRaises(ValueError):extract("987654321000\n987654321000\n1\n987654321001",1)
    def test_invalid_output(self):
        with self.assertRaises(ValueError):extract("987654321000\nerror\n987654321001",1)

if __name__=="__main__":unittest.main()
