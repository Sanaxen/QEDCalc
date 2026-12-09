import unittest
from examples import three_loop_stage5_vp05_lower_frontier as m
class FrontierTest(unittest.TestCase):
    def test_choose(self):
        k=list(m.m.BASE);k[4]=-1;k=tuple(k)
        checks=[[{"candidate_only":False,"remainder":[[list(k),1]]}]]
        self.assertEqual(m.choose(checks,set(),204,{m.m.BASE},{}),[k])
        self.assertEqual(m.choose(checks,{k},204,{m.m.BASE},{}),[])
        self.assertEqual(m.choose(checks,set(),204,{m.m.BASE},{k:{}}),[])
    def test_candidate_excluded(self):
        k=m.m.BASE
        self.assertEqual(m.choose([[{"candidate_only":False,"remainder":[[list(k),1]]}]],set(),204,{k},{}),[])
    def test_outside_sector(self):
        k=list(m.m.BASE);k[0]=1
        self.assertEqual(m.choose([[{"candidate_only":False,"remainder":[[k,1]]}]],set(),204,set(),{}),[])
if __name__=="__main__":unittest.main()
