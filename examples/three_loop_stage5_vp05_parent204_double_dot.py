"""Parametric double-dot scalar recurrence; one unresolved initial integral."""
import json,time,itertools
from examples import three_loop_stage5_vp05_parent204_mandatory as m
dot=m.dot;sp=m.sp;d=m.d;b=m.b;old=m.old
ROOT=m.ROOT.parent/"vp05_stage5_parent204_double_dot"
SOURCE=m.ROOT/"summary.json"
SHA="148905159ed52223a313f3c976be06d195e80d04b6b7956d2f2a58c3fe9cbb9f"
SLOTS=(2,3,6,7)
def classify(key):
    if m.cov.sector(key)!=204 or m.cov.degree(key)[1]!=2 or m.cov.degree(key)[0]!=-key[4]:
        raise ValueError("Scalar double-dot scope")
    if any(key[i]==3 for i in SLOTS):return "H"
    return "K" if key[2]==key[3]==2 or key[6]==key[7]==2 else "X"
def recurrence(nmax=3):
    if not 0<=nmax<=8:raise ValueError("Bounded scalar scope")
    _,dots=dot.rules(nmax+1)
    # Third coefficient multiplies unresolved K0, not a registered master.
    D=[tuple(x)+(sp.S.Zero,) for x in dots]
    K=X=(sp.S.Zero,sp.S.Zero,sp.S.One)
    H=tuple(sp.cancel((3*d-10)*v/4-3*k/2) for v,k in zip(D[0],K))
    out=[];checks=[]
    for n in range(nmax+1):
        out.append({"H":H,"K":K,"X":X})
        a3= (0,(d-2)*(d-4)*dot.scalar.moment(n)/8,0)
        a2c=(0,(d-2)*(d+n-2)*dot.scalar.moment(n)/4,0)
        hn=tuple(sp.cancel(2*h+k-(d-4)*v/2+a) for h,k,v,a in zip(H,K,D[n],a3))
        kn=tuple(sp.cancel(4*h+2*k-(d-6)*v) for h,k,v in zip(H,K,D[n]))
        xn=tuple(sp.cancel(4*x-(d-3)*v+a) for x,v,a in zip(X,D[n],a2c))
        residuals={
            "common_mass_scaling": [sp.cancel(4*h+2*k+4*x-(3*d+2*n-10)*v) for h,k,x,v in zip(H,K,X,D[n])],
            "bubble_w_ibp": [sp.cancel(-2*v+2*a-2*hp+kp) for v,a,hp,kp in zip(D[n],a3,hn,kn)],
            "bubble_u_21": [sp.cancel((d-4)*v-2*k-4*h+2*hp-2*a) for v,k,h,hp,a in zip(D[n],K,H,hn,a3)],
            "bubble_u_12": [sp.cancel((d-6)*v-4*h-2*k+kp) for v,h,k,kp in zip(D[n],H,K,kn)],
            "cross_bubble": [sp.cancel(4*x-xp-(d-3)*v+a) for x,xp,v,a in zip(X,xn,D[n],a2c)]}
        if any(v!=0 for rr in residuals.values() for v in rr):raise ValueError("Scalar identity mismatch")
        checks.append({"n":n,"identities":{k:list(map(str,v)) for k,v in residuals.items()}})
        H,K,X=hn,kn,xn
    return out,checks
def verify_permutations(props):
    dot.verify_geometry(props)
    _,moms=dot.s.m.cov.centered(props)
    w,u,v,p,q=old.MOM
    lines=(u+w,-u,v,-v-w)
    for perm in itertools.permutations(range(4)):
        a,b0,c,e=[lines[i] for i in perm]
        mapping=(a+b0,-b0,c)
        if abs(sp.Matrix(mapping).jacobian([w,u,v]).det())!=1:raise ValueError("Vacuum permutation Jacobian")
        sub=dict(zip((w,u,v),mapping))
        if any(sp.expand(lines[i].subs(sub,simultaneous=True)-lines[j])!=0 for i,j in enumerate(perm)):
            raise ValueError("Vacuum permutation")
        if any(sp.expand(moms[slot].subs(sub,simultaneous=True)**2-moms[SLOTS[j]]**2)!=0 for slot,j in zip(SLOTS,perm)):
            raise ValueError("Propagator permutation")
    return 24
def run():
    start=time.monotonic()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    prior=b.v.load(SOURCE);pins.update(prior["evidence"]);b.r.check_pins(pins)
    b.v.require(prior["status"]=="VP05_SECTOR204_MANDATORY_IBP_NOT_CLOSURE" and len(prior["checks"])==15 and all(x["exact_pass"] is True for x in prior["checks"]),"Mandatory evidence")
    props=old.build_family_spec("VP05_full").propagators
    b.v.require(old.digest(old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    permutations=verify_permutations(props)
    rows,checks=recurrence()
    results=[]
    for n,row in enumerate(rows):
        for i,j in itertools.combinations_with_replacement(SLOTS,2):
            key=list(m.BASE);key[4]=-n;key[i]+=1;key[j]+=1
            kind=classify(key);vals=row[kind]
            item={"integral":key,"class":kind,"coefficients":list(map(str,vals)),"resolved_to_registered_candidates":vals[2]==0}
            results.append(item);print("VP05_DOUBLE_DOT_RULE",json.dumps(item),flush=True)
    initial=list(m.BASE);initial[2]=initial[3]=2
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_SECTOR204_DOUBLE_DOT_PARAMETRIC_NOT_CLOSURE","basis":[list(m.BASE),list(m.MASTER),initial],"unresolved_initial_integral":initial,"permutations":permutations,"results":results,"checks":checks,"full_closure_proven":False,"evidence":pins}
    m.cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"rules":len(results),"resolved":sum(x["resolved_to_registered_candidates"] for x in results),"identity_checks":len(checks)*5,"permutations":permutations,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
