import unittest
from examples import three_loop_stage5_vp05_202203_witness_replay as m
class WitnessTest(unittest.TestCase):
    def test_combination_and_rank(self):
        r=(1,);x=(2,);c=(3,)
        result=m.linear_combination([({r:1,x:1},1),({x:1,c:2},-1)],101)
        self.assertEqual(result,{r:1,c:99})
        self.assertEqual(m.independent_rank([{r:1},{r:2},{x:1}],101),2)
    def test_decode(self):
        r=(1,);c=(3,);ref=((2,),(0,0))
        w={"kind":"residual_relation","point":[101,17,7],"row":[[[1],1],[[3],99]],"sources":[[[2],[0,0],5]]}
        self.assertEqual(m.decode_witness(w,(101,17,7),{r},{c},{ref}),({r:1,c:99},{ref:5}))
        with self.assertRaises(Exception):m.decode_witness(w,(101,17,7),{r},{c},set())
if __name__=="__main__":unittest.main()
