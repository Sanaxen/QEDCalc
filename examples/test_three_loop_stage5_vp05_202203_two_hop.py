import unittest,time
from examples import three_loop_stage5_vp05_202203_two_hop as m
class TwoHopTest(unittest.TestCase):
    def test_frontier(self):
        r=(1,);x=(2,);c=(3,);y=(4,)
        self.assertEqual(m.frontier_weights([{r:1,x:2,c:3,y:4},{r:2,x:1,c:1}],{r:5},{c}),{x:10})
        self.assertEqual(m.frontier_weights([{r:1,x:2},{x:1}],{r:5},set()),{})
    def test_indirect_relation(self):
        e=m.Engine(101,{(3,)},time.monotonic()+10)
        a=m.Auxiliary(e,{(1,)},{(3,)})
        a.insert({(1,):1,(2,):1},0)
        a.insert({(2,):1,(3,):2},1)
        self.assertEqual(a.stats()["residual_rank"],1)
        self.assertEqual(a.relations[0]["trace"],{0:1,1:100})
if __name__=="__main__":unittest.main()
