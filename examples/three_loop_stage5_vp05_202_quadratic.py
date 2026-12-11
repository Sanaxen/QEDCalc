"""Rank-two external tensor projection and exact S4 moment span audit."""
import json,time,itertools
from examples import three_loop_stage5_vp05_202_sector202_linear as l
a=l.a;b=l.b;j=l.j;sp=l.sp;p=l.p
ROOT=l.ROOT.parent/"vp05_stage5_202_quadratic"
SOURCE=l.ROOT.parent/"vp05_stage5_202_linear_integration"/"report_1796955021200453500.json"
SHA="20a02a706b8e8ba264cbebc6c282626ad720a242a45bce23f28df60196059068"

def project(poly):
    d,z=a.old.D,a.old.Z
    x=[a.old.dot(i,3) for i in range(3)]
    q=[a.old.dot(i,4) for i in range(3)]
    out=0
    for powers,c in sp.Poly(poly,*x).terms():
        indices=[i for i,n in enumerate(powers) for _ in range(n)]
        if len(indices)==0:val=1
        elif len(indices)==1:val=-q[indices[0]]/2
        elif len(indices)==2:
            i,k=indices
            val=q[i]*q[k]/4+(1-z/4)/(d-1)*(a.old.dot(min(i,k),max(i,k))-q[i]*q[k]/z)
        else:raise ValueError("Tensor rank exceeds two")
        out+=c*val
    return sp.expand(out)

def calculate(props,keys,masters,deadline):
    center,original,lines,maps=a.geometry(props)
    inverse=a.s.inverse_polys(props);pp=a.s.polys(props)
    def evaluate(k):
        j.check_host()
        if time.monotonic()>deadline:raise TimeoutError("Quadratic budget")
        if tuple(max(0,v) for v in k)!=a.BASE:raise ValueError("Denominator scope")
        raw=sp.prod(pp[i]**(-v) for i,v in enumerate(k) if v<0)
        centered=a.transform(raw,center)
        projected=project(centered)
        avg=a.average(projected,lines)
        row,_=a.expand_integral(avg,original,props,inverse)
        top,lower,remaining,proofs=a.reduce_pinches(row,props,deadline)
        return l.moments.combine((1,top),(1,lower),(1,remaining)),{"centered":str(centered),"projected":str(projected),"averaged":str(avg),"expanded":p.encode(row),"pinch_proofs":proofs,"unresolved_pinches":p.encode(remaining)}
    local=sorted(k for k in masters if j.cov.sector(k)==202)
    if len(local)!=3:raise ValueError("Local master scope")
    base=[evaluate(k) for k in local]
    targets=[evaluate(k) for k in keys]
    columns=sorted(set().union(*(set(row) for row,_ in base+targets))- (masters-set(local)))
    mat=sp.Matrix([[row.get(k,0) for row,_ in base] for k in columns])
    out=[]
    for key,(row,proof) in zip(keys,targets):
        rhs=sp.Matrix([row.get(k,0) for k in columns])
        try:
            coeff,params=mat.gauss_jordan_solve(rhs)
        except ValueError:
            out.append({"target":list(key),"candidate_only":False,"reason":"not_in_averaged_candidate_span","row":p.encode(row),"certificate":proof});continue
        if params.rows:
            out.append({"target":list(key),"candidate_only":False,"reason":"nonunique_moment_span","row":p.encode(row),"certificate":proof});continue
        coeff=[sp.cancel(c) for c in coeff]
        remainder=l.moments.combine((1,row),*[(-c,r) for c,(r,_) in zip(coeff,base)])
        result={k:c for k,c in zip(local,coeff) if c}
        a.add(result,remainder,1)
        if not set(result)<=masters:raise RuntimeError("Noncandidate remainder")
        l.moments.require_equal(row,l.moments.combine(*[(c,r) for c,(r,_) in zip(coeff,base)],(1,remainder)),"Exact moment replay")
        out.append({"target":list(key),"candidate_only":True,"row":p.encode(result),"certificate":proof,"moment_remainder":p.encode(remainder),"coefficients":[str(c) for c in coeff]})
    return {"records":out,"basis":[{"target":list(k),"row":p.encode(r),"certificate":c} for k,(r,c) in zip(local,base)],"columns":[list(k) for k in columns]}

def run():
    st=time.monotonic();deadline=st+540
    b.r.check_pins({str(SOURCE):SHA});src=b.v.load(SOURCE)
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_LINEAR_INTEGRATION_NOT_RETENTION" and src["analytic_replay_verified"] and len(src["lanes"])==2,"Integration scope")
    remaining=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(remaining[0]==remaining[1] and len(remaining[0])==16 and all(x["symmetry_residuals"]["rank_after"]==16 for x in src["lanes"]),"Residual scope")
    keys=sorted(k for k in remaining[0] if j.cov.sector(k)==202)
    b.v.require(len(keys)==2 and all(sum(-v for v in k if v<0)==2 for k in keys),"Quadratic scope")
    b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Boundary pin")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(masters)==63,"Master count")
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    result=calculate(props,keys,masters,deadline)
    b.v.require(result==calculate(props,keys,masters,deadline),"Analytic replay")
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_QUADRATIC_NOT_RETENTION",**result,"analytic_replay_verified":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    for row in result["records"]:print("VP05_QUADRATIC_RULE",json.dumps({k:v for k,v in row.items() if k!="certificate"}),flush=True)
    print("VP05_QUADRATIC_REPORT",path,flush=True)
    print("VP05_STAGE5_QUADRATIC_NOT_RETENTION",json.dumps({"candidate_only":sum(x["candidate_only"] for x in result["records"]),"targets":2,"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
