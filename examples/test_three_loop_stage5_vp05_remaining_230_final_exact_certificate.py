import unittest
from fractions import Fraction
from examples.three_loop_stage5_vp05_remaining_230_final_exact_certificate import *

class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(TARGETS),3)
        self.assertTrue(all(sector(k)==230 for k in TARGETS))
        self.assertNotIn(RES,TARGETS)
    def test_self_symmetry(self):
        z=sp.Symbol("z");g=sp.Matrix([[1,-z/2],[-z/2,z]])
        v=[(0,)*5]*12
        v[1]=(1,0,0,1,0);v[2]=(1,0,0,1,1);v[5]=(0,1,0,0,0);v[6]=(0,0,1,0,0);v[7]=(1,0,1,0,0)
        q=dict(external=[[1,1],[0,-1]],mapping=[[1,0,0,0,0],[0,1,0,0,0],[-1,0,-1,0,0]],
               matched_lines=[[1,2,1],[2,1,1],[5,5,1],[6,7,-1],[7,6,-1]])
        ref=dict(key=RES,transformed=encode({PARTNER:F.one}),row=encode({RES:F.one,PARTNER:-F.one}))
        self.assertEqual(verify_self_symmetry(q,ref,v,[1]*12,g),{RES:F.one,PARTNER:-F.one})
        q["mapping"][2]=[0,0,1,0,0]
        with self.assertRaises(RuntimeError):verify_self_symmetry(q,ref,v,[1]*12,g)
    def test_exact_record_and_regeneration(self):
        class A:
            one=Fraction(1)
            def native(self,v):return (Fraction(int(v.numer.get((0,0),0))),Fraction(int(v.denom.get((0,0),0))))
            def multiply(self,x,y):return (x[0]*y[0],x[1]*y[1])
            def add(self,x,y):return (x[0]*y[1]+x[1]*y[0],x[1]*y[1])
        class U:
            def eliminate_step(self,a,row,k,p):native_axpy(a,row,p,neg(row[k]))
            def normalize(self,a,row,k):
                c=row[k];return {j:a.multiply(v,(c[1],c[0])) for j,v in row.items()}
        class N:
            def canonical_row(self,a,row):return [[list(k),str(v[0]/v[1])] for k,v in sorted(row.items())]
        a=A();u=U();x,y,m=((i,)+(0,)*11 for i in (1,2,3))
        rows=[{y:F.one,m:-F.one},{x:F.one,y:-2*F.one}]
        test=certificate_record(a,u,N(),x,rows,[0,1],lambda i:rows[i],[{m:2},{m:2}],{m},lambda *args:None)
        self.assertTrue(test["certificate_complete"])
        self.assertEqual(decode(test["exact_rule"]),{m:2*F.one})
        with self.assertRaises(RuntimeError):
            certificate_record(a,u,N(),x,rows,[0,1],lambda i:{},[{m:2},{m:2}],{m},lambda *args:None)
