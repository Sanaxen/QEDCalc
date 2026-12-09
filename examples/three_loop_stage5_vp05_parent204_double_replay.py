"""Replay actual 180 dotted seed IBPs using scalar parametric rules.
Retain unresolved U and any unsupported Laurent term. No closure inference.
"""
import json,time,functools
from examples import three_loop_stage5_vp05_parent204_double_dot as dd
m=dd.m;cov=m.cov;dot=m.dot;b=m.b;sp=m.sp;old=m.old;r=m.r
d,z,t,A,B,C,E=m.d,m.z,m.t,m.A,m.B,m.C,m.E
ROOT=dd.ROOT.parent/"vp05_stage5_parent204_double_replay"
SOURCE=dd.ROOT/"summary.json"
SHA="7074a499e9d229ed737ad95196982c55f15d6e79fcbff870b770357f259813d0"
BASE,MASTER=m.BASE,m.MASTER
def project_linear(poly,key):
    # Average a linear internal invariant. If at least one bubble is
    # symmetric, reflect that bubble. Otherwise the exact conditional
    # average is Laurent in t and must be multiplied by the radial power
    # BEFORE deciding whether an inverse radial denominator survives.
    uv=old.dot(1,2);uw=old.dot(0,1);vw=old.dot(0,2)
    if key[6]==key[7]:poly=poly.subs(uv,-uw/2)
    elif key[2]==key[3]:poly=poly.subs(uv,-vw/2)
    return sp.cancel(t**(-key[4])*r.internal_average(poly))
def terms(poly,key):
    out={}
    num,den=sp.fraction(sp.cancel(poly))
    denpoly=sp.Poly(den,t,A,B,C,E)
    if len(denpoly.terms())!=1:raise ValueError("Non-Laurent projection")
    mon0,c0=denpoly.terms()[0]
    if any(mon0[1:]):raise ValueError("Unexpected line denominator")
    for mon,c in sp.Poly(num,t,A,B,C,E).terms():
        ex=list(max(x,0) for x in key)
        for i,p,q in zip(m.SLOTS,mon,mon0):ex[i]-=p-q
        k=tuple(ex);out[k]=out.get(k,0)+sp.cancel(c/c0)
    return {k:sp.cancel(v) for k,v in out.items() if v!=0}
def run():
    start=time.monotonic()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    prior=b.v.load(SOURCE);pins.update(prior["evidence"]);b.r.check_pins(pins)
    b.v.require(prior["status"]=="VP05_SECTOR204_DOUBLE_DOT_PARAMETRIC_NOT_CLOSURE" and len(prior["results"])==40,"Double-dot scope")
    U=tuple(prior["unresolved_initial_integral"]);basis=(BASE,MASTER,U)
    b.v.require(prior["basis"]==[list(k) for k in basis],"Basis")
    cp=cov.ROOT/"summary.json";b.v.require(pins.get(str(cp))==m.SHA,"Coverage pin")
    data=b.v.load(cp)
    saved=[x for x in data["checks"] if cov.degree(x["seed"])[1]==1]
    b.v.require(len(saved)==180,"Dotted source rows")
    props=old.build_family_spec("VP05_full").propagators;kernel=old.build_kernel(props)
    b.v.require(old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    dd.verify_permutations(props)
    _,moms=r.m.cov.centered(props)
    polys=[r.m.cov.structure.r.polynomial(v,p.mass) for v,p in zip(moms,props)]
    avgs=[r.global_average(p) for p in polys]
    common=m.shell.common
    reducers={sec:b.f.Reducer(props,sec,start+540) for sec in common.SECTORS}
    b.v.require(str(b.a.PILOT) in pins and str(common.ROOT/"extension.json") in pins,"Affine evidence pins")
    pilot=b.v.load(b.a.PILOT);ext=b.v.load(common.ROOT/"extension.json")
    maps={x["sector"]:x["map"] for x in ext["results"]}
    for sec,red in reducers.items():
        b.v.require(red.map in pilot["maps"] if sec in b.f.SECTORS else red.map==maps[sec],"Lower affine map")
    J,D=dot.rules(6);double,_=dd.recurrence(6)
    def vec(vals):return {k:sp.cancel(v) for k,v in zip(basis,vals) if v!=0}
    for item in prior["results"]:
        key=tuple(item["integral"])
        b.v.require(vec(map(sp.sympify,item["coefficients"]))==vec(double[-key[4]][dd.classify(key)]),"Saved double-dot rule mismatch")
    @functools.lru_cache(maxsize=4096)
    def scalar(key):
        sec=cov.sector(key);n=-key[4];s,nd=cov.degree(key)
        if key[4]>0:return {key:sp.S.One}
        if sec==204 and s==n and 0<=n<=6:
            if nd==0:return vec(J[n])
            if nd==1:return vec(D[n])
            if nd==2:return vec(double[n][dd.classify(key)])
        if sec in reducers and common.kind(key)=="factorized":
            red=reducers[sec];b.a.begin_seed(red)
            return {MASTER:sp.cancel(red.reduce(key))}
        if common.kind(key)=="zero":return {}
        return {key:sp.S.One}
    @functools.lru_cache(maxsize=4096)
    def reduce(key):
        sec=cov.sector(key)
        others=[i for i,v in enumerate(key) if v<0 and i!=4]
        if sec!=204 or not others:return scalar(key)
        if len(others)!=1 or key[others[0]]!=-1:return {key:sp.S.One}
        poly=project_linear(avgs[others[0]],key)
        # At n=0 for split dots, inverse radial terms are retained; no
        # unverified change of basis or dropping terms.
        out={}
        for k,c in terms(poly,key).items():
            for j,v in scalar(k).items():out[j]=out.get(j,0)+c*v
        return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0}
    checks=[];constraints=[]
    for idx,item in enumerate(saved):
        seed=tuple(item["seed"]);ij=tuple(item["operator"])
        raw=m.shell.q.exact_row(seed,kernel[ij],*ij)
        b.v.require(m.shell.p.encode(raw)==item["raw"],"Original source mismatch")
        rem={}
        for k,c in raw.items():
            for j,v in reduce(k).items():rem[j]=rem.get(j,0)+c*v
        rem={k:sp.cancel(v) for k,v in rem.items() if sp.cancel(v)!=0}
        unknown=set(rem)-set(basis)
        if not unknown and rem and U not in rem:raise ValueError("Complete nonzero residual "+str((seed,ij,rem)))
        if not unknown and U in rem:
            constraints.append({"row":idx,"coefficients":m.shell.p.encode({k:sp.cancel(-v/rem[U]) for k,v in rem.items() if k!=U})})
        checks.append({"seed":list(seed),"operator":list(ij),"raw":item["raw"],"remainder":m.shell.p.encode(rem),"unknown":[list(k) for k in sorted(unknown)],"parametric_pass":not rem})
        if (idx+1)%15==0:print("VP05_DOUBLE_REPLAY_PROGRESS",idx+1,180,flush=True)
    if constraints:
        candidate={tuple(k):sp.sympify(v) for k,v in constraints[0]["coefficients"]}
        for c in constraints:
            got={tuple(k):sp.sympify(v) for k,v in c["coefficients"]}
            b.v.require(all(sp.cancel(got.get(k,0)-candidate.get(k,0))==0 for k in got.keys()|candidate.keys()),"Inconsistent U constraints")
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_SECTOR204_DOUBLE_REPLAY_NOT_CLOSURE","checks":checks,"constraints":constraints,"unresolved_initial_integral":list(U),"full_closure_proven":False,"evidence":pins}
    cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"rows":len(checks),"parametric_pass":sum(x["parametric_pass"] for x in checks),"blocked_rows":sum(bool(x["unknown"]) for x in checks),"constraints":len(constraints),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
