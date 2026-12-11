"""Sector203 conditional pair angular identities; exact local screen only.

At fixed pair sum K, the relative loop coordinate B can be rotated in
the transverse space. The polynomial antisymmetric generator below is
K^2 times a wedge of two K-transverse spectator vectors. Its divergence
at fixed K and spectators is zero; active denominators must be invariant.
No division by loop-dependent Gram determinants is used.
"""
import itertools,json,time
from examples import three_loop_stage5_vp05_203_quadratic_domain as d
o=d.original;a=o.a;b=o.b;j=o.j;p=o.p;sp=o.sp
ROOT=o.ROOT.parent/"vp05_stage5_203_conditional_angular"
SOURCE=o.ROOT.parent/"vp05_stage5_203_quadratic_integration"/"report_1797024939032938600.json"
SHA="805c50ee487916974b4813f8f469333277d5d19f334550746154deb1cf7c8241"
RECEIPT=o.ROOT/"report_1797023870075107200.json"
RECEIPT_SHA="2877b8930ce8ff70fda49718108ab6020205395af840800e515dea619b94431f"

def generate(props,lower,deadline):
    center,original,lines,_=a.geometry(props)
    pp=a.s.polys(props);inverse=a.s.inverse_polys(props)
    mom=a.old.MOM;u,w,t,P,Q=mom
    cp=[a.transform(x,center) for x in pp]
    active=[i for i,n in enumerate(o.s.BASE) if n>0]
    seeds=[i for i,n in enumerate(o.s.BASE) if not n]
    out=[]
    for name,B,K,signs,spectators in (
        ("uv",u,Q-w-t,(1,0,0,0,0),(P,Q,w)),
        ("wt",w,w+t,(0,1,-1,0,0),(P,Q,u))):
        for X,Y in itertools.combinations(spectators,2):
            # G = K² (X_perp (Y_perp.B) - Y_perp (X_perp.B)).
            # In independent pair coordinates this is a traceless linear
            # map on B; K, X and Y are held fixed by the variation.
            K2=a.sq(K);BK=a.product(B,K);XK=a.product(X,K);YK=a.product(Y,K)
            XB=a.product(X,B);YB=a.product(Y,B)
            def gd(V):
                XV=a.product(X,V);YV=a.product(Y,V);KV=a.product(K,V)
                return sp.expand(K2*(XV*YB-YV*XB)-BK*(XV*YK-YV*XK)-KV*(XK*YB-YK*XB))
            b.v.require(gd(B)==0 and gd(K)==0,"Angular tangent")
            dots=[gd(V) for V in mom]
            derivs=[sp.expand(signs[i]*dots[h]+signs[h]*dots[i]) for i,h in a.old.PAIRS]
            def deriv(poly):
                return sp.expand(sum(sp.diff(poly,x)*v for x,v in zip(a.old.X,derivs) if v))
            b.v.require(all(deriv(cp[i])==0 for i in active),"Active denominator variation")
            for seed in seeds:
                j.check_host()
                if time.monotonic()>deadline:raise TimeoutError("Conditional angular budget")
                angular=deriv(cp[seed])
                if not angular:continue
                raw=a.transform(angular,original)
                pol=sp.Poly(sp.expand(raw.subs(inverse,simultaneous=True)),*a.old.Y)
                rem=sp.Poly(sp.expand(pol.as_expr().subs(dict(zip(a.old.Y,pp)),simultaneous=True)-raw),*a.old.X)
                b.v.require(all(sp.cancel(c)==0 for _,c in rem.terms()),"Polynomial inverse replay")
                expanded={tuple(x-y for x,y in zip(o.s.BASE,mon)):sp.cancel(c) for mon,c in pol.terms() if c}
                row=o.reduce_row(expanded,lower)
                if row:out.append({"pair":name,"spectators":[str(X),str(Y)],"seed":seed+1,"angular":str(angular),"expanded":p.encode(expanded),"equation":p.encode(row)})
            print("VP05_203_ANGULAR_GENERATOR",json.dumps({"pair":name,"spectators":[str(X),str(Y)],"rows":len(out)}),flush=True)
    return out

def run():
    st=time.monotonic();deadline=st+7140
    j.check_host();b.r.check_pins({str(SOURCE):SHA,str(RECEIPT):RECEIPT_SHA})
    src=b.v.load(SOURCE);rec=b.v.load(RECEIPT)
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA
    b.v.require(pins.get(str(RECEIPT))==RECEIPT_SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Input pins")
    b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_203_QUADRATIC_INTEGRATION_NOT_RETENTION" and src["exact_algebra_replayed"] and not src["production_inserted"],"Source scope")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==10,"Residual scope")
    residual=residuals[0];targets={k for k in residual if o.undotted(k) and o.degree(k)==2}
    b.v.require(len(targets)==5,"Target scope")
    lower={}
    def add(k,r):
        b.v.require(set(r)<=masters,"Lower support")
        if k in masters:
            delta={k:sp.S.One};a.add(delta,r,-1);b.v.require(not delta,"Protected identity");return
        if k in lower:o.s.l.moments.require_equal(lower[k],r,"Lower overlap")
        else:lower[k]=r
    for x in src["exact_rules"]:add(tuple(x["target"]),p.decode(x["row"]))
    for k,v in src["auxiliary_exact_rules"]:add(tuple(k),p.decode(v))
    oldpath=o.e.joint.pa.ROOT/"report_1796816194363796400.json"
    b.v.require(str(oldpath) in pins,"Parent pin")
    for k,v in b.v.load(oldpath)["integrated_rules"]:add(tuple(k),o.e.joint.pa.s.lower.decode(v))
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    certs=generate(props,lower,deadline)
    b.v.require(certs==generate(props,lower,deadline),"Independent angular replay")
    unique={}
    for row in [p.decode(r) for r in rec["equations"]]+[p.decode(x["equation"]) for x in certs]:
        rr=o.reduce_row(row,lower)
        if rr:unique[json.dumps(p.encode(rr),sort_keys=True)]=rr
    rows=list(unique.values())
    cols=set().union(*(set(r) for r in rows))
    b.r.check_pins(pins);j.check_host();ROOT.mkdir(exist_ok=True)
    # Save independent generation receipt before potentially heavy solve.
    path=ROOT/f"angular_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_203_ANGULAR_INPUT_NOT_REDUCTION","certificates":certs,"equations":[p.encode(r) for r in rows],"targets":[list(k) for k in sorted(targets)],"analytic_replay_verified":True,"production_inserted":False,"evidence":pins})
    print("VP05_203_ANGULAR_INPUT",path,flush=True)
    print("VP05_203_ANGULAR_SOLVE",json.dumps({"new_rows":len(certs),"equations":len(rows),"columns":len(cols)}),flush=True)
    b.v.require(len(rows)<=300 and len(cols)<=300,"Angular screen size limit")
    rules,unknown,known,rank,nrank=d.exact_solve(rows,masters)
    accepted={k:r for k,r in rules.items() if k in targets}
    b.r.check_pins(pins);j.check_host()
    result=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_STAGE5_203_ANGULAR_NOT_RETENTION","input":str(path),"rank":rank,"unknown_rank":nrank,"unknowns":[list(k) for k in unknown],"rules":[[list(k),p.encode(r)] for k,r in sorted(accepted.items())],"all_rules":[[list(k),p.encode(r)] for k,r in sorted(rules.items())],"analytic_replay_verified":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_203_ANGULAR_REPORT",result,flush=True)
    print("VP05_STAGE5_203_ANGULAR_NOT_RETENTION",json.dumps({"rank":rank,"resolved":len(accepted),"targets":5,"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
