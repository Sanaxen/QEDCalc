import unittest
from fractions import Fraction
from examples.three_loop_stage5_vp05_remaining_206_exact_certificate import *

class Tests(unittest.TestCase):
    def test_equivalence(self):
        a,b,c,d=((i,)+(0,)*11 for i in range(1,5))
        comp=components([(a,b),(b,c),(d,d)])
        self.assertEqual(choose_rules(comp,{c},{a,b,d}),{a:{c:F.one},b:{c:F.one}})
        self.assertEqual(choose_rules(comp,set(),{a,b}),{b:{a:F.one}})
        with self.assertRaises(RuntimeError):choose_rules(comp,{b,c},{a})
    def test_map(self):
        a=(1,)+(0,)*11;b=(0,1)+(0,)*10
        vectors=[(1,0,0,0,0),(0,1,0,0,0)]+[(0,0,1,0,0)]*10
        masses=[1]*12
        rec=dict(key=a,transformed=encode({b:F.one}),mapping=[["0","1","0","0","0"],["1","0","0","0","0"],["0","0","1","0","0"]],matched_lines=[[0,1,1]])
        self.assertEqual(check_map(rec,vectors,masses),(a,b))
        rec["matched_lines"]=[[0,1,-1]]
        with self.assertRaises(RuntimeError):check_map(rec,vectors,masses)
    def test_native_witness(self):
        class A:
            one=Fraction(1)
            def native(self,v):return (Fraction(int(v.numer.get((0,0),0))),Fraction(int(v.denom.get((0,0),0))))
            def multiply(self,x,y):return (x[0]*y[0],x[1]*y[1])
            def add(self,x,y):return (x[0]*y[1]+x[1]*y[0],x[1]*y[1])
        class U:
            def eliminate_step(self,a,row,k,p):
                c=row[k];native_axpy(a,row,p,neg(c))
            def normalize(self,a,row,k):
                c=row[k];return {j:a.multiply(v,(c[1],c[0])) for j,v in row.items()}
        a=A();u=U();x,y,m=((i,)+(0,)*11 for i in (1,2,3))
        rows=[{y:F.one,m:-F.one},{x:F.one,y:-2*F.one}]
        out,weights,relations=exact_certificate(a,u,rows,{m},x,lambda *args:None)
        self.assertEqual(out[m][0]/out[m][1],2)
        check={x:(a.one,a.one)};native_axpy(a,check,out,(-a.one,a.one))
        for i,c in weights.items():native_axpy(a,check,{k:a.native(v) for k,v in rows[i].items()},neg(c))
        self.assertFalse(check);self.assertFalse(relations)
