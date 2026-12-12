import unittest
from examples.three_loop_stage5_vp05_203_coupled_witness import insert,witness_keys

class WitnessTests(unittest.TestCase):
    def test_chain(self):
        p={};g={};m={(0,)};t={(1,)}
        self.assertEqual(insert({(2,):2,(1,):3,(0,):4},p,g,0,m,t,7),(2,))
        self.assertEqual(insert({(2,):2,(1,):5,(0,):1},p,g,1,m,t,7),(1,))
        self.assertEqual(p[(1,)],{(1,):1,(0,):2})
        self.assertEqual(witness_keys(g,{(1,)}),{(1,),(2,)})
        self.assertEqual(g[(1,)][1],(((2,),2),))
    def test_zero_and_protected(self):
        p={};g={}
        self.assertIsNone(insert({},p,g,0,{(0,)},{(1,)},7))
        with self.assertRaises(ValueError):
            insert({(0,):1},p,g,1,{(0,)},{(1,)},7)

if __name__=="__main__":unittest.main()
