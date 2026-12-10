import unittest,time
from examples import three_loop_stage5_vp05_202203_rank_only as m
from examples.three_loop_stage5_vp05_202203_triangular import Auxiliary as Dag
class RankOnlyTest(unittest.TestCase):
    def test_matches_dag(self):
        args=({(1,),(2,)},{(4,)},{(1,)})
        a=m.Auxiliary(m.Engine(101,{(4,)},time.monotonic()+10),*args)
        b=Dag(m.Engine(101,{(4,)},time.monotonic()+10),*args)
        rows=[{(1,):1,(3,):2},{(3,):2,(2,):3,(4,):5},{(2,):2,(4,):1},{(4,):1}]
        for i,row in enumerate(rows):
            a.insert(row,i);b.insert(row,i)
        self.assertEqual(a.piv,{k:r for k,(r,node) in b.piv.items()})
        self.assertEqual([(r["kind"],r["row"]) for r in a.relations],[(r["kind"],r["row"]) for r in b.relations])
        self.assertEqual(a.terms,b.row_terms)
        self.assertEqual(a.stats()["upper_rank"],1)
        self.assertEqual(a.stats()["lower_rank"],1)
        self.assertEqual(a.stats()["candidate_relations"],1)
    def test_memory(self):
        v=m.memory_sample()
        self.assertTrue("unavailable" in v or v["peak_working_set_bytes"]>=v["working_set_bytes"]>0)
if __name__=="__main__":unittest.main()
