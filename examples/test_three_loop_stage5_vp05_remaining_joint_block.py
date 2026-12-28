import unittest
from itertools import islice
from examples.three_loop_stage5_vp05_remaining_joint_block import *

class Tests(unittest.TestCase):
    def test_order(self):
        def k(s):return tuple(int(bool(s&(1<<i))) for i in range(12))
        base=[[{k(77):1,k(229):2,k(238):3}],[{k(237):4}]]
        self.assertEqual(next_sector(base,{k(238)},[]),237)
        self.assertEqual(next_sector(base,{k(238)},[237]),229)
        self.assertEqual(next_sector(base,{k(238)},[237,229]),77)
        self.assertIsNone(next_sector(base,{k(238)},[237,229,77]))
    def test_plan(self):
        k=(1,0,1,0,0,1,1,1,0,-4,0,0)
        rows=list(islice(seed_plan(229,{k}),100))
        self.assertEqual(rows[0],k)
        self.assertEqual(len(set(rows)),len(rows))
        self.assertTrue(all(sector(j)==229 for j in rows))
    def test_sparse(self):
        k=(1,)*12
        self.assertEqual(sparse([[list(k),3]],7),{k:3})
        for bad in ([[list(k),0]],[[list(k),7]],[[list(k),3],[list(k),4]]):
            with self.assertRaises(Exception):sparse(bad,7)
    def test_summary(self):
        k=(1,)*12;m=(1,)+(0,)*11
        s=summarize([[{m:1}],[{k:2}]], [k],{m})
        self.assertEqual([x["candidate_only"] for x in s],[1,0])
        self.assertEqual([x["top_resolved"] for x in s],[1,0])
    def test_overlap(self):
        a=(1,)*12;b=(2,)+(1,)*11;m=(1,)+(0,)*11
        self.assertEqual(upper_overlap([[{m:1},{b:1}],[{a:1},{m:1}]], [a,b],{m}),[])
        self.assertEqual(upper_overlap([[{m:1},{b:1}],[{m:1},{m:1}]], [a,b],{m}),[a])
