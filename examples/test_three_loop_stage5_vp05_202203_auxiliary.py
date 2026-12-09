import unittest,time
from examples import three_loop_stage5_vp05_202203_auxiliary as m
class AuxiliaryTest(unittest.TestCase):
    def test_nuisance_cancel(self):
        e=m.Engine(101,{(3,)},time.monotonic()+10)
        a=m.Auxiliary(e,{(1,)},{(3,)})
        a.insert({(1,):1,(2,):1},0)
        a.insert({(2,):1,(3,):2},1)
        self.assertEqual(a.stats()["residual_rank"],1)
        r=a.relations[0]
        self.assertEqual(r["row"],{(1,):1,(3,):99})
        self.assertEqual(r["trace"],{0:1,1:100})
        self.assertEqual(e.ops,0)
        pool=[((1,),(0,0)),((2,),(0,1))]
        selected,w=m.choose_support([a,a],pool,{(1,):4},2)
        self.assertEqual(selected,pool)
        self.assertEqual(len(w),2)
    def test_no_nuisance_only_selection(self):
        e=m.Engine(101,set(),time.monotonic()+10)
        a=m.Auxiliary(e,{(1,)},set())
        a.insert({(1,):1,(2,):1},0)
        self.assertEqual(m.choose_support([a,a],[((1,),(0,0))],{(1,):1},1),([],[]))
if __name__=="__main__":unittest.main()
