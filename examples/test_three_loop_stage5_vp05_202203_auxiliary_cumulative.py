import unittest,time
from examples import three_loop_stage5_vp05_202203_auxiliary_cumulative as m
class CumulativeTest(unittest.TestCase):
    def test_cross_batch(self):
        e=m.Engine(101,{(3,)},time.monotonic()+10)
        a=m.Auxiliary(e,{(1,)},{(3,)})
        a.insert({(1,):1,(2,):1},0)
        self.assertEqual(a.stats()["residual_rank"],0)
        fresh=m.Auxiliary(e,{(1,)},{(3,)})
        fresh.insert({(2,):1,(3,):2},1)
        self.assertEqual(fresh.stats()["residual_rank"],0)
        a.insert({(2,):1,(3,):2},1)
        self.assertEqual(a.stats()["residual_rank"],1)
        self.assertEqual(a.relations[0]["trace"],{0:1,1:100})
        self.assertEqual(a.relations[0]["row"],{(1,):1,(3,):99})
        pool=[((1,),(0,0)),((2,),(0,1))]
        self.assertEqual(m.choose_support([a,a],pool,{(1,):1},2)[0],pool)
        self.assertEqual(m.choose_support([a,a],pool,{(1,):1},1),([],[]))
if __name__=="__main__":unittest.main()
