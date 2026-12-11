"""Conditional rank-two pair moments, with invariant polynomial weights.

For equal-mass pair B,K-B, L=B-K/2. At fixed K and L.K, the transverse second moment is isotropic in d-1 dimensions. The polynomial identity uses T=K^2 L-(L.K)K and its contractions. Any division by K^2 is represented by an actual propagator exponent shift, not a scalar coefficient.
"""
import itertools,json,time
from examples import three_loop_stage5_vp05_203_conditional_angular as g
o=g.o;a=g.a;b=g.b;j=g.j;p=g.p;sp=g.sp;d=g.d
ROOT=g.ROOT.parent/"vp05_stage5_203_conditional_tensor"

def generate(props,lower,deadline):
    center,original,lines,_=a.geometry(props)
    pp=a.s.polys(props);inverse=a.s.inverse_polys(props)
    u,w,t,P,Q=a.old.MOM
    cp=[a.transform(x,center) for x in pp]
    active=[i for i,n in enumerate(o.s.BASE) if n]
    D=a.old.D
    records=[]
    for name,B,K,other,swap in (
        ("uv",u,Q-w-t,w,(Q-u-w-t,w,t,P,Q)),
        ("wt",w,w+t,u,(u,t,w,P,Q))):
        # Exchange of the equal-mass lines and invariance of spectators.
        b.v.require(sorted(str(a.transform(cp[i],swap)) for i in active)==sorted(str(cp[i]) for i in active),"Pair exchange")
        b.v.require(all(a.transform(a.product(K,V),swap)==a.product(K,V) for V in (K,P,Q,other)),"Fixed spectators")
        L=B-K/2
        K2=a.sq(K);L2=a.sq(L);LK=a.product(L,K)
        for X,Y in itertools.combinations_with_replacement((P,Q,other),2):
            j.check_host()
            if time.monotonic()>deadline:raise TimeoutError("Tensor budget")
            LX=a.product(L,X);LY=a.product(L,Y)
            XK=a.product(X,K);YK=a.product(Y,K);XY=a.product(X,Y)
            TX=sp.expand(K2*LX-LK*XK);TY=sp.expand(K2*LY-LK*YK)
            # Both sides polynomial; no loop-dependent division.
            weighted=sp.expand((D-1)*TX*TY-(K2*L2-LK**2)*(K2*XY-XK*YK))
            # When K^2 is an exact propagator coordinate, remove common
            # powers pointwise by changing that propagator exponent.
            raw=a.transform(weighted,original)
            pol=sp.Poly(sp.expand(raw.subs(inverse,simultaneous=True)),*a.old.Y)
            shift=[0]*len(o.s.BASE)
            kraw=a.transform(K2,original)
            kp=sp.Poly(sp.expand(kraw.subs(inverse,simultaneous=True)),*a.old.Y)
            # Only a monomial proportional to one propagator is accepted.
            if len(kp.terms())==1:
                mon,c=kp.terms()[0]
                if sum(mon)==1 and c!=0 and not c.free_symbols and o.s.BASE[mon.index(1)]>0:
                    i=mon.index(1)
                    # Divide by K^2 using a genuine extra/dotted denominator.
                    shift[i]=1
                    pol=sp.Poly(pol.as_expr()/c,*a.old.Y)
            check=pol.as_expr().subs(dict(zip(a.old.Y,pp)),simultaneous=True)
            if any(shift):
                check*=kp.terms()[0][1]
            rem=sp.Poly(sp.expand(check-raw),*a.old.X)
            b.v.require(all(sp.cancel(c)==0 for _,c in rem.terms()),"Tensor inverse replay")
            expanded={tuple(x+y-z for x,y,z in zip(o.s.BASE,shift,mon)):sp.cancel(c) for mon,c in pol.terms() if c}
            row=o.reduce_row(expanded,lower)
            records.append({"pair":name,"spectators":[str(X),str(Y)],"weight":str(weighted),"pair_square":str(kp.as_expr()),"denominator_shift":shift,"expanded":p.encode(expanded),"equation":p.encode(row)})
        print("VP05_203_TENSOR_PAIR",json.dumps({"pair":name,"pair_square":str(kp.as_expr()),"rows":len(records)}),flush=True)
    return records

def run():
    st=time.monotonic();deadline=st+7140
    j.check_host();b.r.check_pins({str(g.SOURCE):g.SHA,str(g.RECEIPT):g.RECEIPT_SHA})
    src=b.v.load(g.SOURCE);rec=b.v.load(g.RECEIPT)
    pins=dict(src["evidence"]);pins[str(g.SOURCE)]=g.SHA;b.r.check_pins(pins)
    b.v.require(pins.get(str(g.RECEIPT))==g.RECEIPT_SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Pins")
    b.v.require(src["status"]=="VP05_STAGE5_203_QUADRATIC_INTEGRATION_NOT_RETENTION" and src["exact_algebra_replayed"] and not src["production_inserted"],"Source")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==10,"Scope")
    targets={k for k in residuals[0] if o.undotted(k) and o.degree(k)==2}
    b.v.require(len(targets)==5,"Targets")
    lower={}
    def add(k,r):
        b.v.require(set(r)<=masters,"Support")
        if k in masters:
            delta={k:sp.S.One};a.add(delta,r,-1);b.v.require(not delta,"Protected identity");return
        if k in lower:o.s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    for x in src["exact_rules"]:add(tuple(x["target"]),p.decode(x["row"]))
    for k,v in src["auxiliary_exact_rules"]:add(tuple(k),p.decode(v))
    oldpath=o.e.joint.pa.ROOT/"report_1796816194363796400.json"
    b.v.require(str(oldpath) in pins,"Parent pin")
    for k,v in b.v.load(oldpath)["integrated_rules"]:add(tuple(k),o.e.joint.pa.s.lower.decode(v))
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    certs=generate(props,lower,deadline)
    b.v.require(certs==generate(props,lower,deadline),"Tensor replay")
    unique={}
    for r in [p.decode(x) for x in rec["equations"]]+[p.decode(x["equation"]) for x in certs]:
        r=o.reduce_row(r,lower)
        if r:unique[json.dumps(p.encode(r),sort_keys=True)]=r
    rows=list(unique.values());cols=set().union(*(set(r) for r in rows))
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    path=ROOT/f"tensor_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_203_TENSOR_INPUT_NOT_REDUCTION","certificates":certs,"equations":[p.encode(r) for r in rows],"targets":[list(k) for k in sorted(targets)],"analytic_replay_verified":True,"production_inserted":False,"evidence":pins})
    print("VP05_203_TENSOR_INPUT",path,flush=True)
    print("VP05_203_TENSOR_SOLVE",json.dumps({"equations":len(rows),"columns":len(cols)}),flush=True)
    b.v.require(len(rows)<=400 and len(cols)<=1000,"Tensor screen size")
    rules,unknown,known,rank,nrank=d.exact_solve(rows,masters)
    accepted={k:r for k,r in rules.items() if k in targets}
    b.r.check_pins(pins);j.check_host()
    result=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_STAGE5_203_TENSOR_NOT_RETENTION","input":str(path),"rank":rank,"unknown_rank":nrank,"rules":[[list(k),p.encode(r)] for k,r in sorted(accepted.items())],"all_rules":[[list(k),p.encode(r)] for k,r in sorted(rules.items())],"analytic_replay_verified":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_203_TENSOR_REPORT",result,flush=True)
    print("VP05_STAGE5_203_TENSOR_NOT_RETENTION",json.dumps({"rank":rank,"resolved":len(accepted),"targets":5,"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
