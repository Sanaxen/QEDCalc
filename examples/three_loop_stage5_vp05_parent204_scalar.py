"""Exact scalar recurrence for centered VP05 sector204, m2=1."""
import sympy as sp
from math import comb
d=sp.Symbol("d")
def moment(n):
    return sp.cancel(2**n*sum(comb(n,2*j)*sp.factorial2(2*j-1)/sp.prod(d+2*k for k in range(j)) for j in range(n//2+1)))
def coefficients(nmax=6):
    rows=[(sp.S.One,sp.S.Zero)]
    for n in range(nmax):
        a,b=rows[-1];c=4*d+8*n-8;den=3*d+2*n-6
        rows.append((sp.cancel(c*a/den),sp.cancel((c*b+4*(d-2)*moment(n))/den)))
    return rows
def target1(rows):
    return tuple(sp.cancel(rows[6][i]+60/d*rows[5][i]+720/(d*(d+2))*rows[4][i]+960/(d*(d+2)*(d+4))*rows[3][i]) for i in range(2))
def evaluate(x,pt):
    p,z,dim=pt
    a,b=sp.fraction(x.subs(d,dim))
    return int(a)*pow(int(b),-1,p)%p
def find_projection(results,target):
    matches=[x for x in results if tuple(x["integral"])==tuple(target)]
    if len(matches)!=1:
        raise ValueError("Expected exactly one projection for "+str(tuple(target)))
    return matches[0]
def main():
    import json,time
    from examples import three_loop_stage5_vp05_parent204_covariance as cov
    b=cov.b
    source=cov.ROOT/"summary.json"
    sha="8ebeb91f66478d8f3388112477d3cf47198a8211ce0842a9d1758f4e2144e9a9"
    root=cov.ROOT.parent/"vp05_stage5_parent204_scalar"
    with b.c._controller_lock():
        b.c._cache_registry_once()
        pins={str(source):sha};b.r.check_pins(pins)
        data=b.v.load(source);pins.update(data["evidence"]);b.r.check_pins(pins)
        props=b.old.build_family_spec("VP05_full").propagators
        b.v.require(b.old.digest(b.old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
        cov.centered(props)
        base=b.s.BASE;master=b.f.a.CAND
        def key(n):
            x=list(base);x[4]=-n;return x
        rows=coefficients()
        old=b.v.load(cov.SOURCE)
        for pt,trial in zip(b.old.POINTS,old["trials"]):
            t=trial[2]
            b.v.require(t["target"]==key(6) and dict((tuple(k),v) for k,v in t["remainder"])=={base:evaluate(rows[6][0],pt),master:evaluate(rows[6][1],pt)},"J6 point comparison")
        t1=target1(rows)
        projection=find_projection(data["results"],b.s.pilot_targets()[0])
        expected={tuple(key(6)):sp.S.One,tuple(key(5)):60/d,tuple(key(4)):720/(d*(d+2)),tuple(key(3)):960/(d*(d+2)*(d+4))}
        got={tuple(k):sp.sympify(v,locals={"d":d}) for k,v in projection["projected_expansion"]}
        b.v.require(got.keys()==expected.keys() and all(sp.cancel(got[k]-v)==0 for k,v in expected.items()),"Projection comparison")
        payload={"status":"VP05_SECTOR204_SCALAR_RECURRENCE_NOT_CLOSURE","source_sha256":sha,"masters":[list(base),list(master)],"scalar_rules":[{"n":n,"integral":key(n),"coefficients":[str(x) for x in r],"points":[[evaluate(x,pt) for x in r] for pt in b.old.POINTS]} for n,r in enumerate(rows)],"target1":{"integral":projection["integral"],"coefficients":[str(x) for x in t1],"points":[[evaluate(x,pt) for x in t1] for pt in b.old.POINTS]},"J6_two_point_match":True,"full_closure_proven":False,"evidence":pins}
        b.r.check_pins(pins);root.mkdir(exist_ok=True)
        b.s.common.save(root/"summary.json",payload)
        print(payload["status"],json.dumps({"target1":payload["target1"],"scalar_rules":len(rows)}),flush=True)
if __name__=="__main__":main()
