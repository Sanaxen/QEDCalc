import unittest,time
from examples import three_loop_stage5_vp05_202203_triangular as m
from examples.three_loop_stage5_vp05_202203_sector203 import Auxiliary as Expanded
class TriangularTest(unittest.TestCase):
    def test_dag_equivalence(self):
        e=m.Engine(101,{(4,)},time.monotonic()+10)
        a=m.Auxiliary(e,{(1,),(2,)},{(4,)},{(1,)})
        old=Expanded(m.Engine(101,{(4,)},time.monotonic()+10),{(1,),(2,)},{(4,)})
        rows=[{(1,):1,(3,):2},{(3,):2,(2,):3,(4,):5}]
        for i,row in enumerate(rows):a.insert(row,i);old.insert(row,i)
        self.assertEqual(a.stats()["upper_rank"],1)
        rel=a.relations[0];trace=a.expand(rel["node"])
        actual={}
        for i,c in trace.items():
            for k,v in rows[i].items():actual[k]=(actual.get(k,0)+c*v)%101
        self.assertEqual({k:v for k,v in actual.items() if v},rel["row"])
        # Old ordering may normalize on lower residual; compare spans.
        r=old.relations[0];f=rel["row"][(2,)]*pow(r["row"][(2,)],-1,101)%101
        self.assertEqual(rel["row"],{k:v*f%101 for k,v in r["row"].items()})
        self.assertEqual(trace,{k:v*f%101 for k,v in r["trace"].items()})
    def test_lower_only(self):
        a=m.Auxiliary(m.Engine(101,{(4,)},time.monotonic()+10),{(1,),(2,)},{(4,)},{(1,)})
        a.insert({(2,):1,(4,):2},0)
        self.assertEqual(a.stats()["upper_rank"],0)
        self.assertEqual(a.stats()["lower_rank"],1)
if __name__=="__main__":unittest.main()
