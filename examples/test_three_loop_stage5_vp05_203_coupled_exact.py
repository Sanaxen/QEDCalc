import unittest
from sympy import QQ
from examples.three_loop_stage5_vp05_203_coupled_exact import dynamic_insert

class DynamicPivotTests(unittest.TestCase):
    def test_generic_new_lead(self):
        F=QQ.frac_field("d","z")
        d,z=F.gens
        row,k=dynamic_insert({(3,):d-17,(2,):F.one}, {}, {(0,)}, lambda x:x,F)
        self.assertEqual(k,(3,))
        self.assertEqual(row[(2,)],F.one/(d-17))
        self.assertEqual(row[k],F.one)
    def test_eliminate_existing(self):
        F=QQ
        piv={(3,):{(3,):F.one,(2,):F(2)}}
        row,k=dynamic_insert({(3,):F(2),(2,):F(5)},piv,{(0,)},lambda x:x,F)
        self.assertEqual(k,(2,))
        self.assertEqual(row,{(2,):F.one})
    def test_protected_and_zero(self):
        F=QQ
        self.assertEqual(dynamic_insert({(0,):F.one},{},{(0,)},lambda x:x,F)[1],(0,))
        self.assertEqual(dynamic_insert({},{},{(0,)},lambda x:x,F),({},None))

if __name__=="__main__":unittest.main()
