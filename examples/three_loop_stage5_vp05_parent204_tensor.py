"""Exact conditional angular projection for centered VP05 sector204.

The scalar backend accepts only nonnegative w^2 powers. Negative powers
remaining after exact summation are explicitly reported, never discarded.
"""
import argparse, functools, json, math, shutil, time
import sympy as sp
from examples import three_loop_stage5_vp05_parent204_covariance as cov
from examples import three_loop_stage5_vp05_parent204_scalar as scalar
b=cov.b
old=b.old
d=old.D
z=old.Z
t,A,B,C,E=sp.symbols("t A B C E")
h,j=sp.symbols("h j")
ROOT=cov.ROOT.parent/"vp05_stage5_parent204_tensor"
SOURCE=cov.ROOT.parent/"vp05_stage5_parent204_scalar"/"summary.json"
SHA="c12d959a9c85e0b11824f9da0b2e05b34265c9257e1e14ce2b39ed3e3400fff5"
# In centered variables A=P3, B=P4, C=P7, E=P8.
# Dot products of w with u,v are fixed by denominator differences.
uw=(A-B-t)/2
vw=(E-C-t)/2
u2=B+1
v2=C+1
ur=u2-uw**2/t
vr=v2-vw**2/t

@functools.lru_cache(maxsize=4096)
def angular(counts, gram, dim):
    """Pairing multiplicities for repeated vector contractions."""
    if not sum(counts):return sp.S.One
    if sum(counts)%2:return sp.S.Zero
    i=next(k for k,n in enumerate(counts) if n)
    a=list(counts);a[i]-=1
    out=0
    for j,n in enumerate(a):
        if n:
            q=a.copy();q[j]-=1
            out+=n*gram[i][j]*angular(tuple(q),gram,dim+2)
    return out/dim

def project(poly,guard=lambda:None,phase=lambda name:None):
    # First average u at fixed w,v,p,q. Then average v at fixed w,p,q.
    # Use ordinary polynomial variables for contractions before projection.
    wp,wq,vp,vq,vnorm,uv,up,uq=sp.symbols("wp wq vp vq vnorm uv up uq")
    sub={old.dot(0,0):t,old.dot(0,1):uw,old.dot(0,2):vw,
         old.dot(0,3):wp,old.dot(0,4):wq,old.dot(1,1):u2,
         old.dot(1,2):uv,old.dot(1,3):up,old.dot(1,4):uq,
         old.dot(2,2):v2,old.dot(2,3):vp,old.dot(2,4):vq}
    def avg(expr,variables,parallel,gram,radius):
        out={}
        for powers,coef in sp.Poly(expr,*variables).terms():
            guard()
            for counts in __import__("itertools").product(*(range(n+1) for n in powers)):
                n=sum(counts)
                if n%2:continue
                weight=sp.prod(math.comb(a,c)*p**(a-c) for a,c,p in zip(powers,counts,parallel))
                term=sp.expand(coef*weight*radius**(n//2)*angular(counts,gram,d-1))
                for item in sp.Add.make_args(term):
                    # Collect Laurent monomials before forming a large Add.
                    c,m=item.as_independent(d,z,as_Add=False)
                    # Separate d,z coefficients instead of expanding a giant
                    # nested symbolic expression at the end of the stage.
                    mon,fac=c,m
                    out[mon]=out.get(mon,0)+fac
            if len(out)>300000:raise RuntimeError("Sparse projection term cap")
        phase("angular_collect")
        return sp.Add(*(mon*sp.cancel(fac) for mon,fac in out.items() if fac))
    gu=((v2-vw**2/t,vp-vw*wp/t,vq-vw*wq/t),
        (vp-vw*wp/t,1-wp**2/t,-z/2-wp*wq/t),
        (vq-vw*wq/t,-z/2-wp*wq/t,z-wq**2/t))
    gv=((1-wp**2/t,-z/2-wp*wq/t),(-z/2-wp*wq/t,z-wq**2/t))
    phase("u_projection")
    first=avg(sp.expand(poly.subs(sub,simultaneous=True)),(uv,up,uq),
              (uw*vw/t,uw*wp/t,uw*wq/t),gu,ur)
    phase("v_projection")
    second=avg(first,(vp,vq),(vw*wp/t,vw*wq/t),gv,vr)
    phase("w_projection")
    out=0
    for (i,j),coef in sp.Poly(second,wp,wq).terms():
        guard()
        out+=coef*cov.isotropic_moment(i,j,t,1,-z/2,z,d)
    phase("projected_cancel")
    return sp.cancel(out)

def tadpole(n,power,shift):
    # Integral of (x^2)^power / (x^2-1) times (x.w)^n.
    # Shifted numerator already expanded before use.
    if n%2:return sp.S.Zero
    return t**(n//2)*sp.factorial2(n-1)/sp.prod(d+2*k for k in range(n//2))

@functools.lru_cache(maxsize=256)
def bubble_factor(a,b):
    """Integral A^a B^b/(A B), as polynomial coefficients of B(t), A1.
    a,b are nonnegative numerator exponents. With one propagator pinched,
    shift the remaining massive line to the origin and average its numerator.
    Both pinched gives a scaleless polynomial integral in DR.
    """
    if a==b==0:return (sp.S.One,sp.S.Zero)
    if a and b:return (sp.S.Zero,sp.S.Zero)
    n=max(a,b)-1
    # Cancel one denominator; remaining numerator is ((x+w)^2-1)^n.
    # x^2-1 factors cancel the last denominator -> polynomial/scaleless.
    # Only (t+2*x.w)^n survives.
    value=sum(math.comb(n,k)*t**(n-k)*2**k*tadpole(k,0,0) for k in range(n+1))
    return (sp.S.Zero,sp.cancel(value))

def reduce_projected(expr,guard=lambda:None):
    # Keep t as coefficient when collecting denominator monomials.
    pieces=[sp.S.Zero]*3
    for (a,b,c,e),coef in sp.Poly(expr,A,B,C,E).terms():
        guard()
        x,y=bubble_factor(a,b);v,w=bubble_factor(c,e)
        pieces[0]+=coef*x*v
        pieces[1]+=coef*(x*w+y*v)
        pieces[2]+=coef*y*w
    pieces=[sp.cancel(x) for x in pieces]
    # pieces[2]*A1^2 can be dropped only for polynomial t: scaleless
    # massless integrals also vanish for integer Laurent powers in DR.
    # Fail closed for anything other than Laurent polynomials.
    def laurent(x):
        num,den=sp.fraction(sp.cancel(x))
        denpoly=sp.Poly(den,t)
        if len(denpoly.terms())!=1:raise ValueError("Non-Laurent radial coefficient")
        (k,),c=denpoly.terms()[0]
        return {n[0]-k:sp.cancel(v/c) for n,v in sp.Poly(num,t).terms() if v}
    radial=[laurent(x) for x in pieces]
    negative=[sorted(n for n in r if n<0) for r in radial[:2]]
    if any(negative):
        return None,radial,negative
    rows=scalar.coefficients(max(radial[0],default=0))
    a=sum(c*rows[n][0] for n,c in radial[0].items())
    b=sum(c*rows[n][1] for n,c in radial[0].items())+sum(c*scalar.moment(n) for n,c in radial[1].items())
    return (sp.cancel(a),sp.cancel(b)),radial,negative

def evaluate(x,pt):
    prime,zz,dim=pt
    num,den=sp.fraction(sp.cancel(x.subs({d:dim,z:zz})))
    return int(num)*pow(int(den),-1,prime)%prime

def run(hours):
    start=time.monotonic();deadline=start+hours*3600
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Tensor budget")
        if shutil.disk_usage(ROOT.parent).free<b.r.FLOOR:raise RuntimeError("Disk reserve")
        b.f.e.b.a.memory()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    props=old.build_family_spec("VP05_full").propagators
    b.v.require(old.digest(old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    _,moms=cov.centered(props)
    polys=[cov.structure.r.polynomial(m,p.mass) for m,p in zip(moms,props)]
    base,master=b.s.BASE,b.f.a.CAND
    source=b.v.load(cov.SOURCE)
    targets=b.s.pilot_targets()
    residual={tuple(k) for trial in source["trials"] for r in trial for k,v in r["remainder"] if tuple(k) not in (base,master)}
    ROOT.mkdir(exist_ok=True)
    results=[]
    order=[targets[i] for i in (0,2,4,6,1,3,5,7)]
    order+=sorted(residual-set(order))
    for idx,key in enumerate(order):
        guard()
        if tuple(max(x,0) for x in key)!=base:raise ValueError("Non-unit denominator powers")
        dest=ROOT/f"target{idx:02d}.json"
        if dest.exists():
            item=b.v.load(dest)
            b.v.require(item["integral"]==list(key) and item["source_sha256"]==SHA,"Checkpoint scope")
            # Recompute radial reduction from saved projected expression,
            # not the expensive angular stages.
            symbols={str(s):s for s in (t,A,B,C,E,d,z)}
            rr,rad,neg=reduce_projected(sp.sympify(item["projected"],locals=symbols),guard)
            b.v.require(item["negative_powers"]==neg and item["radial"]==[[[n,str(c)] for n,c in sorted(r.items())] for r in rad],"Checkpoint radial replay")
            b.v.require((rr is None)==(item["coefficients"] is None),"Checkpoint coefficient scope")
            if rr is not None:
                b.v.require(all(sp.cancel(c-sp.sympify(s,locals=symbols))==0 for c,s in zip(rr,item["coefficients"])) and len(item["coefficients"])==2,"Checkpoint coefficient replay")
                b.v.require(item["points"]==[[evaluate(c,pt) for c in rr] for pt in old.POINTS],"Checkpoint point replay")
        else:
            def phase(name):
                print("VP05_TENSOR_PHASE",json.dumps({"index":idx,"integral":list(key),"phase":name,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
            phase("numerator_expand")
            num=sp.expand(sp.prod(p**(-x) for p,x in zip(polys,key) if x<0))
            projected=project(num,guard,phase)
            phase("radial_reduce")
            result,radial,negative=reduce_projected(projected,guard)
            phase("checkpoint_encode")
            item={"source_sha256":SHA,"integral":list(key),"projected":str(projected),
                  "radial":[[[n,str(c)] for n,c in sorted(r.items())] for r in radial],
                  "negative_powers":negative,"coefficients":None if result is None else list(map(str,result)),
                  "points":None if result is None else [[evaluate(x,pt) for x in result] for pt in old.POINTS]}
        # Existing known values are mandatory if the projection is complete.
        if key in targets:
            ti=targets.index(key)
            if ti in (0,2,4,6):
                expected=data["target1"]["points"] if ti==0 else [[dict((tuple(k),v) for k,v in trial[ti]["remainder"]).get(m,0) for m in (base,master)] for trial in source["trials"]]
                if item["points"] is not None:
                    b.v.require(item["points"]==expected,"Known target mismatch")
                    item["known_match"]=True
                else:item["known_match"]=False
        pins[str(dest)]=b.s.common.save(dest,item);results.append(item)
        print("VP05_TENSOR_TARGET",json.dumps({"index":idx,"integral":list(key),"coefficients":item["coefficients"],"negative_powers":item["negative_powers"],"known_match":item.get("known_match"),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
        angular.cache_clear()
    b.r.check_pins(pins)
    payload={"status":"VP05_SECTOR204_TENSOR_DIAGNOSTIC_NOT_CLOSURE","source_sha256":SHA,"results":results,"evidence":pins,"full_closure_proven":False}
    b.s.common.save(ROOT/"summary.json",payload)
    print(payload["status"],flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=2:ap.error("Budget <=2h")
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        run(args.hours)
if __name__=="__main__":main()
