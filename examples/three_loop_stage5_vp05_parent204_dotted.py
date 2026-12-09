"""Bounded scalar single-dot diagnostic for the centered sector204 vacuum.
No production changes; exact local IBP identities, not full closure.
"""
import json,time
from examples import three_loop_stage5_vp05_parent204_residual_replay as r
from examples import three_loop_stage5_vp05_parent204_scalar as scalar
s=r.s;b=r.b;sp=r.sp;d=r.d;t=r.t;A,B,C,E=r.A,r.B,r.C,r.E
ROOT=r.ROOT.parent/"vp05_stage5_parent204_dotted"
SOURCE=r.ROOT/"summary.json"
SHA="3b74fb80ea4c9a7798834c898a13a390884bbfb8bc7bbcd7800e49af568b1c24"

def rules(nmax=3):
    rows=scalar.coefficients(nmax)
    return rows,[tuple(sp.cancel((3*d+2*n-8)*x/8) for x in row) for n,row in enumerate(rows)]

def verify_ibp(nmax=2):
    # Original u-divergence with vector u, denominators A=(u+w)^2-1,
    # B=u^2-1. Other bubble independent of u.
    raw=d-2*(B+1)/B-(A+B+2-t)/A
    canonical=d-3-2/B-(2-t)/A-B/A
    if sp.cancel(raw-canonical)!=0:raise ValueError("u IBP algebra")
    rows,dots=rules(nmax+1)
    for n in range(nmax+1):
        for i in range(2):
            pinch=(d-2)*scalar.moment(n)/2 if i==1 else 0
            if sp.cancel((d-3)*rows[n][i]-4*dots[n][i]+dots[n+1][i]-pinch)!=0:
                raise ValueError("Exact bubble IBP mismatch")
    return nmax+1

def verify_geometry(props):
    s.verify_geometry(props)
    _,moms=s.m.cov.centered(props)
    w,u,v,p,q=r.old.MOM
    # Generators preserve w^2 and permute all four equal-mass lines.
    for mapping,perm in [([w,-u-w,v],(3,2,6,7)),([w,u,-v-w],(2,3,7,6)),([w,v,u],(7,6,3,2))]:
        if abs(sp.Matrix(mapping).jacobian([w,u,v]).det())!=1:raise ValueError("Jacobian")
        sub=dict(zip([w,u,v],mapping))
        for i,j in zip((2,3,6,7),perm):
            if props[i].mass!="m2" or props[j].mass!="m2" or sp.expand(moms[i].subs(sub,simultaneous=True)**2-moms[j]**2)!=0:
                raise ValueError("Dot symmetry")
    for i,expected in zip((2,3,6,7),(u+w,u,v,v+w)):
        if sp.expand(moms[i]**2-expected**2)!=0:raise ValueError("Centered geometry")
    if sp.expand(moms[4]**2-w**2)!=0 or props[4].mass!="0":raise ValueError("Radial numerator")

def run():
    start=time.monotonic()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    b.v.require(len(data["checks"])==16 and all(x["match"] is True for x in data["checks"]),"Prior replay")
    props=r.old.build_family_spec("VP05_full").propagators
    b.v.require(r.old.digest(r.old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    verify_geometry(props)
    count=verify_ibp()
    rows,dots=rules()
    base=b.s.BASE
    ROOT.mkdir(exist_ok=True)
    results=[]
    for n in range(3):
        for slot in (2,3,6,7):
            key=list(base);key[4]=-n;key[slot]=2
            coeff=dots[n]
            item={"integral":key,"coefficients":list(map(str,coeff)),
                  "points":[[scalar.evaluate(x,pt) for x in coeff] for pt in r.old.POINTS]}
            pins[str(ROOT/f"dot_n{n}_p{slot+1}.json")]=b.s.common.save(ROOT/f"dot_n{n}_p{slot+1}.json",item)
            results.append(item)
            print("VP05_DOT_RESULT",json.dumps(item),flush=True)
    b.r.check_pins(pins)
    payload={"status":"VP05_SECTOR204_SCALAR_DOTS_NOT_CLOSURE","results":results,
             "masters":[list(base),list(b.f.a.CAND)],"exact_bubble_ibp_checks":count,
             "independent_historical_ibp_comparison":False,"full_closure_proven":False,"evidence":pins}
    b.s.common.save(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"resolved":len(results),"exact_bubble_ibp_checks":count,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)

def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        run()
if __name__=="__main__":main()
