import unittest
from examples.three_loop_stage5_vp05_203_audited_integration import integrate

M=(1,); A=(2,); B=(3,); P=101
def rank(rows, keep, prime, guard):
    piv={}
    for row in rows:
        row={k:v for k,v in row.items() if k in keep}
        while row:
            k=max(row)
            if k not in piv:
                s=pow(row[k],-1,prime)
                piv[k]={h:v*s%prime for h,v in row.items()}
                break
            c=row[k]
            for h,v in piv[k].items():
                x=(row.get(h,0)-c*v)%prime
                if x:row[h]=x
                else:row.pop(h,None)
    return len(piv),[]
def group():
    return {"rank_after":2,"candidate_only_after":0,"rows":[
        {"target":[4],"normal":[[[2],1],[[3],100]]},
        {"target":[5],"normal":[[[3],1]]}]}
class IntegrationTests(unittest.TestCase):
    def test_conditional_cancellation(self):
        out=integrate(group(),{M},{A,B},{A:{M:2,B:1}},P,rank,lambda:None)
        self.assertEqual(out["rank_after"],1)
        self.assertEqual(out["candidate_only_after"],1)
        self.assertEqual(out["rows"][0]["normal"],[[[1],2]])
        self.assertEqual(out["rows"][1]["free_support"],[[3]])
    def test_reject_cyclic_or_outside_rule(self):
        for rhs in ({A:1},{(9,):1}):
            with self.assertRaises(RuntimeError):
                integrate(group(),{M},{A,B},{A:rhs},P,rank,lambda:None)
    def test_reject_baseline_change(self):
        data=group();data["rank_after"]=1
        with self.assertRaises(RuntimeError):
            integrate(data,{M},{A,B},{A:{M:2}},P,rank,lambda:None)
if __name__=="__main__":unittest.main()
