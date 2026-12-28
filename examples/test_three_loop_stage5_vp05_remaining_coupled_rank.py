import unittest
from examples.three_loop_stage5_vp05_remaining_coupled_rank import *

class Tests(unittest.TestCase):
    def test_full_lower_relation(self):
        t=(1,1)+(0,)*10;l=(1,)+(0,)*11;m=(0,1)+(0,)*10
        e=Coupled(POINTS[0],{m},{t,l})
        rows=[{t:1,l:e.p-1},{t:1,m:e.p-1}]
        for i,row in enumerate(rows):e.insert(row,i)
        out,w=e.form({l:1},True);self.assertEqual(out,{m:1})
        check={l:1}
        for i,c in w.items():axpy(check,rows[i],-c,e.p)
        self.assertEqual(check,out)
    def test_candidate_protection(self):
        m=(1,)+(0,)*11;e=Coupled(POINTS[0],{m},set())
        e.insert({m:1},0);self.assertEqual(e.relations,1);self.assertFalse(e.piv)
    def test_seed_plan(self):
        k=(1,0,1,0,0,1,1,3,0,-3,-1,0)
        rows=local_plan(229,{k},50)
        self.assertEqual(rows[0],k);self.assertEqual(len(rows),len(set(rows)))
        self.assertTrue(all(valid_seed(j,229) for j in rows))
        self.assertLessEqual(len(rows),50)
