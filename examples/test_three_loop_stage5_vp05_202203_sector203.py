import unittest,time
from examples import three_loop_stage5_vp05_202203_sector203 as m
class Sector203Test(unittest.TestCase):
    def test_dependency_inventory(self):
        r202=(0,1,0,1,0,0,1,1,0,0,0,0)
        r203=(1,1,0,1,0,0,1,1,0,0,0,0)
        c=(1,0,0,1,0,0,1,0,0,0,0,0)
        checks=[[{"target":list(r203),"remainder":[[list(r202),2],[list(r203),1],[list(c),3]]}]]
        self.assertEqual(m.dependency_inventory(checks,{c})[0][0]["residual_sectors"],{"202":1,"203":1})
    def test_lower_sector_nuisance(self):
        e=m.Engine(101,{(3,)},time.monotonic()+10)
        a=m.Auxiliary(e,{(1,)},{(3,)})
        a.insert({(1,):1,(2,):1},0)
        self.assertEqual(a.stats()["residual_rank"],0)
        a.insert({(2,):1,(3,):2},1)
        self.assertEqual(a.stats()["residual_rank"],1)
        w=m.sector203_witnesses([a],[((1,),(0,0)),((2,),(0,1))],[(101,17,7)],{(1,)})
        self.assertEqual(len(w[0][0]["sources"]),2)
if __name__=="__main__":unittest.main()
