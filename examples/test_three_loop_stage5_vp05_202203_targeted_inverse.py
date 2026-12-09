import unittest,time
from examples import three_loop_stage5_vp05_202203_targeted_inverse as m
class TargetedTest(unittest.TestCase):
    def test_normal(self):
        k=(0,1,0,1,0,0,1,1,0,0,0,0)
        e=m.Engine(1000003,set(),time.monotonic()+5)
        self.assertEqual(m.inverse.normal({k:2},e),{k:2})
        self.assertEqual(len(e.piv),0)
    def test_protected(self):
        k=(0,1,0,1,0,0,1,1,0,0,0,0)
        e=m.Engine(1000003,{k},time.monotonic()+5)
        e.insert({k:1});self.assertEqual(e.candidate_relations,1)
if __name__=="__main__":unittest.main()
