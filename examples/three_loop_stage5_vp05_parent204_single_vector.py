"""Fast exact pure-power projection for the centered four-line vacuum.
No conditional tensor expansion and no inverse radial powers.
"""
import json,time
from math import comb
from examples import three_loop_stage5_vp05_parent204_tensor as m
sp=m.sp; d=m.d; z=m.z
t,A,B,C,E=m.t,m.A,m.B,m.C,m.E
b=m.b; old=m.old
ROOT=m.ROOT.parent/"vp05_stage5_parent204_single_vector"

def average(s2,e2,mass,n=6):
    return sp.expand(sum(comb(n,2*j)*(s2+e2-mass)**(n-2*j)*4**j*(s2*e2)**j*sp.factorial2(2*j-1)/sp.prod(d+2*k for k in range(j)) for j in range(n//2+1)))

def specifications():
    # s^2, E^2, mass squared, after the verified T6 permutation.
    return [(t,1,1),(A+1,z,1),(t,0,0),(B+1,1,0),
            (2*t+2*B-A+1,1,0),(t,1,0),(C+1,1,0),(C+1,z,0)]

def verify_geometry(props):
    _,moms=m.cov.centered(props)
    w,u,v,p,q=old.MOM
    mapping=sp.Matrix([v-u,u,u+w])
    if abs(mapping.jacobian(old.MOM[:3]).det())!=1:raise ValueError("Jacobian")
    sub=dict(zip(old.MOM[:3],mapping))
    for i,j in [(2,6),(3,3),(6,2),(7,7)]:
        if props[i].mass!=props[j].mass or sp.expand(moms[i].subs(sub,simultaneous=True)**2-moms[j]**2)!=0:
            raise ValueError("Vacuum permutation")
    slots=(0,1,4,5,8,9,10,11)
    internal=(w,u+w,w,u,w-u,-w,v,v)
    external=(-p-q,-q,sp.S.Zero,p,-p,p,p,q)
    for n,i in enumerate(slots):
        actual=moms[i].subs(sub,simultaneous=True) if i==9 else moms[i]
        if sp.expand(actual**2-(internal[n]+external[n])**2)!=0:raise ValueError("Numerator mapping")
        expected=specifications()[n]
        if props[i].mass!=("m2" if expected[2] else "0"):raise ValueError("Numerator mass")
        # Verify s^2 and E^2 in actual scalar-product convention.
        pol=m.cov.structure.r.polynomial
        radial={old.dot(0,0):t,old.dot(1,1):B+1,old.dot(2,2):C+1,
                old.dot(0,1):(A-B-t)/2,old.dot(0,2):(E-C-t)/2}
        if sp.expand(pol(internal[n],"0").subs(radial,simultaneous=True)-expected[0])!=0:raise ValueError("Internal norm")
        if sp.expand(pol(sp.sympify(external[n]),"0")-expected[1])!=0:raise ValueError("External norm")
    return list(map(str,mapping))

def run():
    start=time.monotonic()
    pins={str(m.SOURCE):m.SHA};b.r.check_pins(pins)
    data=b.v.load(m.SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    props=old.build_family_spec("VP05_full").propagators
    b.v.require(old.digest(old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    mapping=verify_geometry(props)
    targets=b.s.pilot_targets()
    base,master=b.s.BASE,b.f.a.CAND
    prior=b.v.load(m.cov.SOURCE)
    order=(0,2,4,6,1,3)
    reference={}
    for idx,ti in enumerate(order):
        path=m.ROOT/f"target{idx:02d}.json"
        pins[str(path)]=b.v.digest(path)
        item=b.v.load(path)
        b.v.require(item["integral"]==list(targets[ti]) and item["source_sha256"]==m.SHA,"Checkpoint scope")
        rr,_,neg=m.reduce_projected(sp.sympify(item["projected"],locals={str(s):s for s in (t,A,B,C,E,d,z)}))
        b.v.require(rr is not None and not any(neg) and len(item["coefficients"])==2,"Checkpoint reduction")
        b.v.require(all(sp.cancel(c-sp.sympify(s,locals={"d":d,"z":z}))==0 for c,s in zip(rr,item["coefficients"])),"Checkpoint exact replay")
        b.v.require(item["points"]==[[m.evaluate(c,pt) for c in rr] for pt in old.POINTS],"Checkpoint points")
        reference[ti]=rr
    ROOT.mkdir(exist_ok=True)
    results=[]
    for ti,spec in enumerate(specifications()):
        projected=average(*spec)
        rr,rad,neg=m.reduce_projected(projected)
        b.v.require(rr is not None and not any(neg),"Pure power radial scope")
        points=[[m.evaluate(c,pt) for c in rr] for pt in old.POINTS]
        if ti in reference:
            b.v.require(all(sp.cancel(x-y)==0 for x,y in zip(rr,reference[ti])),"Exact fast path comparison")
        if ti in (2,4,6):
            expected=[[dict((tuple(k),v) for k,v in trial[ti]["remainder"]).get(mk,0) for mk in (base,master)] for trial in prior["trials"]]
            b.v.require(points==expected,"Historical modular comparison")
        item={"target":ti+1,"integral":list(targets[ti]),"projected":str(projected),"coefficients":list(map(str,rr)),"points":points,"negative_powers":neg,"prior_exact_match":ti in reference}
        pins[str(ROOT/f"target{ti+1:02d}.json")]=b.s.common.save(ROOT/f"target{ti+1:02d}.json",item)
        results.append(item)
        print("VP05_SINGLE_VECTOR_TARGET",json.dumps(item),flush=True)
    b.r.check_pins(pins)
    payload={"status":"VP05_SECTOR204_EIGHT_PURE_POWERS_NOT_CLOSURE","permutation":mapping,"masters":[list(base),list(master)],"results":results,"prior_exact_matches":6,"full_closure_proven":False,"evidence":pins}
    b.s.common.save(ROOT/"summary.json",payload)
    print(payload["status"],"elapsed_s",round(time.monotonic()-start,2),flush=True)

def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        run()
if __name__=="__main__":main()
