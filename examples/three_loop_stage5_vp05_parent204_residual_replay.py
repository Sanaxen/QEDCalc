"""Mixed residual diagnostic: exact low-rank external averages first.
No production reduction changes. Unresolved radial poles are retained.
"""
import functools,json,time
from examples import three_loop_stage5_vp05_parent204_single_vector as s
m=s.m;b=s.b;old=s.old;sp=s.sp;d=s.d;z=s.z
t,A,B,C,E=s.t,s.A,s.B,s.C,s.E
ROOT=s.ROOT.parent/"vp05_stage5_parent204_residual_replay"
SOURCE=s.ROOT/"summary.json"
SHA="866b015e4f8ca1ea0850156619d35615fc78e7238832ed4f9df877b05fac21c8"

# Global O(d) average via first projecting external q perpendicular to p,
# then averaging the unit p direction. p^2=1, p.q=-z/2, q^2=z.
def global_average(poly):
    p=tuple(old.dot(i,3) for i in range(3))
    q=tuple(old.dot(i,4) for i in range(3))
    gram=tuple(tuple(old.dot(min(i,j),max(i,j)) for j in range(3)) for i in range(3))
    transverse=tuple(tuple(gram[i][j]-p[i]*p[j] for j in range(3)) for i in range(3))
    out=0
    from itertools import product
    from math import comb
    for powers,coef in sp.Poly(poly,*q).terms():
        for counts in product(*(range(n+1) for n in powers)):
            n=sum(counts)
            if n%2:continue
            weight=sp.prod(comb(a,c)*(-z*p[i]/2)**(a-c) for i,(a,c) in enumerate(zip(powers,counts)))
            out+=coef*weight*(z-z*z/4)**(n//2)*m.angular(counts,transverse,d-1)
    out=sp.expand(out)
    return sp.expand(sum(coef*m.angular(powers,gram,d) for powers,coef in sp.Poly(out,*p).terms()))

def internal_average(poly):
    # After global averaging only u.v remains angular at fixed w.
    uv=old.dot(1,2)
    sub={old.dot(0,0):t,old.dot(0,1):m.uw,old.dot(0,2):m.vw,
         old.dot(1,1):m.u2,old.dot(2,2):m.v2}
    from math import comb
    out=0
    for (n,),coef in sp.Poly(poly,uv).terms():
        moment=sum(comb(n,2*j)*(m.uw*m.vw/t)**(n-2*j)*(m.ur*m.vr)**j*sp.factorial2(2*j-1)/sp.prod(d-1+2*k for k in range(j)) for j in range(n//2+1))
        out+=coef.subs(sub,simultaneous=True)*moment
    return sp.cancel(out)

def run():
    start=time.monotonic()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    props=old.build_family_spec("VP05_full").propagators
    b.v.require(old.digest(old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    s.verify_geometry(props)
    _,moms=m.cov.centered(props)
    polys=[m.cov.structure.r.polynomial(v,p.mass) for v,p in zip(moms,props)]
    base,master=b.s.BASE,b.f.a.CAND
    olddata=b.v.load(m.cov.SOURCE)
    targets=b.s.pilot_targets()
    lookup={tuple(x["integral"]):x["points"] for x in data["results"]}
    b.v.require(set(lookup)==set(targets),"Pure target scope")
    residual=sorted({tuple(k) for trial in olddata["trials"] for row in trial for k,v in row["remainder"] if tuple(k) not in (base,master)}-set(lookup))
    b.v.require(len(residual)==6,"Residual scope")
    ROOT.mkdir(exist_ok=True)
    results=[]
    for idx,key in enumerate(residual):
        b.v.require(tuple(max(x,0) for x in key)==base,"Unit denominator scope")
        print("VP05_RESIDUAL_BEGIN",idx,list(key),flush=True)
        path=ROOT/f"residual{idx:02d}.json"
        if path.exists():
            item=b.v.load(path)
            b.v.require(item["integral"]==list(key) and item["source_sha256"]==SHA,"Checkpoint scope")
            projected=sp.sympify(item["projected"],locals={str(x):x for x in (t,A,B,C,E,d,z)})
        else:
            num=sp.expand(sp.prod(p**(-x) for p,x in zip(polys,key) if x<0))
            print("VP05_RESIDUAL_GLOBAL",idx,flush=True)
            avg=global_average(num)
            print("VP05_RESIDUAL_INTERNAL",idx,flush=True)
            projected=internal_average(avg)
        print("VP05_RESIDUAL_RADIAL",idx,flush=True)
        rr,rad,neg=m.reduce_projected(projected)
        points=None if rr is None else [[m.evaluate(c,pt) for c in rr] for pt in old.POINTS]
        item={"integral":list(key),"source_sha256":SHA,"projected":str(projected),"coefficients":None if rr is None else list(map(str,rr)),"points":points,"negative_powers":neg}
        pins[str(path)]=b.s.common.save(path,item)
        if points is not None:lookup[key]=points
        results.append(item)
        print("VP05_RESIDUAL_RESULT",json.dumps({"index":idx,"points":points,"negative_powers":neg,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
        m.angular.cache_clear()
    checks=[]
    for pi,(pt,trial) in enumerate(zip(old.POINTS,olddata["trials"])):
        prime=pt[0]
        for ti,row in enumerate(trial):
            total=[0,0];missing=[]
            for k,v in row["remainder"]:
                k=tuple(k)
                pair=[1,0] if k==base else [0,1] if k==master else lookup[k][pi] if k in lookup else None
                if pair is None:missing.append(list(k));continue
                total=[(x+v*y)%prime for x,y in zip(total,pair)]
            expected=lookup[tuple(targets[ti])][pi]
            match=None if missing else total==expected
            b.v.require(match is not False,"Historical remainder mismatch")
            checks.append({"point":pi,"target":ti+1,"match":match,"missing":missing,"expected":expected,"replayed":total})
    b.r.check_pins(pins)
    payload={"status":"VP05_SECTOR204_RESIDUAL_REPLAY_NOT_CLOSURE","results":results,"checks":checks,"full_closure_proven":False,"evidence":pins}
    b.s.common.save(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"resolved":sum(x["points"] is not None for x in results),"matches":sum(x["match"] is True for x in checks),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)

def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        run()
if __name__=="__main__":main()
