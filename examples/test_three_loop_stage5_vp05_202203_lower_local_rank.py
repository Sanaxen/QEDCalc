import unittest
from examples import three_loop_stage5_vp05_202203_lower_local_rank as l
class LocalRankTests(unittest.TestCase):
    def test_projection_and_lower_dependency(self):
        t=(1,1,-1,1,0,0,1,0,0,0,0,0)
        u=(1,1,-2,1,0,0,1,0,0,0,0,0)
        low=(1,1,0,0,0,0,1,0,0,0,0,0)
        m=(1,1,0,1,0,0,1,0,0,0,0,0)
        e=l.Local(101,75,{t},{m},lambda:None)
        e.insert({u:1,t:1});e.insert({u:1,low:1})
        self.assertEqual(e.normal({t:1}),{low:1})
        self.assertEqual(l.classify(e.normal({t:1}),75,{m}),"conditional_lower")
        self.assertEqual(e.stats()["nuisance_projection_rank"],1)
        self.assertEqual(e.stats()["target_projection_increment"],1)
        e.insert({low:1,m:2})
        self.assertEqual(e.normal({t:1}),{m:99})
        self.assertEqual(l.classify(e.normal({t:1}),75,{m}),"candidate_only")
        e.insert({m:1})
        self.assertEqual(e.stats()["master_relation_rank"],1)
    def test_unresolved(self):
        t=(1,1,-1,1,0,0,1,0,0,0,0,0)
        e=l.Local(101,75,{t},set(),lambda:None)
        self.assertEqual(l.classify(e.normal({t:1}),75,set()),"unresolved")
if __name__=="__main__":
    unittest.main()
