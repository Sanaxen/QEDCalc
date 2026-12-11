"""Exact rank-one covariance and S4 averaging for the four sector202 linear residuals."""
import json,time
from examples import three_loop_stage5_vp05_202203_basis_inventory as inv
from examples import three_loop_vp05_abc_banana as a
from examples import three_loop_vp05_abc_pair_moments as moments
b=inv.b; j=inv.j; p=a.p; sp=a.sp
ROOT=inv.ROOT.parent/"vp05_stage5_202_sector202_linear"
SOURCE=inv.ROOT/"report_1796953966557562900.json"
SHA="95e0892d6fd1f146271d0b04bc065aec148966fc9181ccdd52459f8d1fe56231"

def calculate(props,keys,masters,deadline):
    center,original,lines,maps=a.geometry(props)
    inverse=a.s.inverse_polys(props);pp=a.s.polys(props)
    def evaluate(poly):
        j.check_host()
        if time.monotonic()>=deadline:raise TimeoutError("Linear audit budget")
        projected=a.covariance(poly);avg=a.average(projected,lines)
        row,_=a.expand_integral(avg,original,props,inverse)
        top,lower,remaining,proofs=a.reduce_pinches(row,props,deadline)
        return moments.combine((1,top),(1,lower),(1,remaining)),{"centered":str(poly),"projected":str(projected),"averaged":str(avg),"expanded":p.encode(row),"pinch_proofs":proofs,"unresolved_pinches":p.encode(remaining)}
    # Independently verify the known first-pair moment before using it.
    X=a.sq(lines[2]+lines[3]);M,_=evaluate(X)
    expected={a.BASE:(a.old.Z+8)/6,moments.T:sp.Rational(4,3)}
    moments.require_equal(M,expected,"Known first pair moment")
    out=[]
    for k in keys:
        if tuple(max(0,x) for x in k)!=a.BASE or sum(-x for x in k if x<0)!=1:raise ValueError("Linear target scope")
        raw=sp.prod(pp[i]**(-x) for i,x in enumerate(k) if x<0)
        row,proof=evaluate(a.transform(raw,center))
        # The average of every linear Lorentz scalar is a combination
        # of the scalar banana and its massive three-tadpole pinch.
        rec={"target":list(k),"row":p.encode(row),"certificate":proof,"candidate_only":set(row)<=masters}
        out.append(rec)
    return out

def run():
    st=time.monotonic();deadline=st+540
    j.check_host();b.r.check_pins({str(SOURCE):SHA})
    src=b.v.load(SOURCE);pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_BASIS_INVENTORY_NOT_INDEPENDENCE" and len(src["residual_coordinates"])==20,"Inventory scope")
    boundary=b.v.load(j.s.lower.SOURCE)
    b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Boundary pin")
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    keys=[tuple(x["integral"]) for x in src["residual_coordinates"] if x["sector"]==202 and x["s"]==1 and x["dots"]==0]
    b.v.require(len(masters)==63 and len(keys)==4 and moments.T in masters and a.BASE in masters,"Master and target scope")
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Physical kernel")
    rows=calculate(props,keys,masters,deadline)
    b.v.require(rows==calculate(props,keys,masters,deadline),"Analytic replay")
    for rec in rows:print("VP05_SECTOR202_LINEAR_RULE",json.dumps(rec),flush=True)
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_SECTOR202_LINEAR_NOT_RETENTION","records":rows,"analytic_replay_verified":True,"production_inserted":False,"promotion_ready":False,"full_closure_proven":False,"evidence":pins})
    print("VP05_SECTOR202_LINEAR_REPORT",path,flush=True)
    print("VP05_STAGE5_SECTOR202_LINEAR_NOT_RETENTION",json.dumps({"candidate_only":sum(r["candidate_only"] for r in rows),"targets":len(rows),"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
