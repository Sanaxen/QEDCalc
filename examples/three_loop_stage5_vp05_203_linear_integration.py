"""Replay external symmetry rules and integrate into both diagnostic lanes."""
import json,time
from examples import three_loop_stage5_vp05_203_linear_external as e
from examples.three_loop_stage5_vp05_202_quadratic_integration import integrate
s=e.s;a=e.a;b=e.b;j=e.j;p=e.p
ROOT=e.ROOT.parent/"vp05_stage5_203_linear_integration"
SOURCE=e.ROOT/"report_1796960641989010200.json"
SHA="4c9ba12543ae8453b03a55a330a7b76fe375db4ae59d36d8c2b4d1f5af392039"

def run():
    st=time.monotonic()
    def guard():
        j.check_host()
        if time.monotonic()-st>=540:raise TimeoutError("Integration budget")
    guard();b.r.check_pins({str(SOURCE):SHA})
    receipt=b.v.load(SOURCE);pins=dict(receipt["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(receipt["status"]=="VP05_STAGE5_203_LINEAR_EXTERNAL_NOT_RETENTION" and receipt["analytic_replay_verified"] and not receipt["production_inserted"],"Receipt scope")
    b.v.require(pins.get(str(e.SOURCE))==e.SHA and pins.get(str(s.SOURCE))==s.SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Source pins")
    prior=b.v.load(e.SOURCE);src=b.v.load(s.SOURCE);boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==14,"Scope")
    residual=residuals[0]
    lower={tuple(x["target"]):p.decode(x["row"]) for x in src["exact_rules"]}
    oldpath=e.joint.pa.ROOT/"report_1796816194363796400.json"
    b.v.require(str(oldpath) in pins,"Lower pin")
    for k,v in b.v.load(oldpath)["integrated_rules"]:
        k=tuple(k);r=e.joint.pa.s.lower.decode(v)
        b.v.require(set(r)<=masters,"Lower support")
        if k in lower:s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    keys=sorted(tuple(k) for k in prior["unknowns"])
    mm,rows,certs=e.calculate(props,keys,lower,st+540)
    original=[p.decode(r) for r in prior["equations"]]
    equations=original+rows
    b.v.require([[str(x) for x in mp] for mp in mm]==receipt["maps"] and certs==receipt["certificates"] and [p.encode(r) for r in equations]==receipt["equations"],"External certificate replay")
    exact,unknown,_,rank,nrank=e.joint.solve(equations,masters)
    exact={k:r for k,r in exact.items() if k in residual}
    b.v.require(rank==nrank==5 and len(unknown)==5 and len(exact)==3 and [[list(k),p.encode(r)] for k,r in sorted(exact.items())]==receipt["rules"],"Rule replay")
    b.v.require(set(exact)=={k for k in residual if max(k)==1 and sum(-n for n in k if n<0)==1},"Rule scope")
    lanes=[]
    for lane,pt in enumerate(j.p.old.POINTS):
        old=src["lanes"][lane];b.v.require(old["point"]==list(pt),"Point scope")
        rules={k:j.p.field_row(r,pt) for k,r in exact.items()}
        groups={name:integrate(old[name],masters,residual,rules,pt[0],guard) for name in ("symmetry_residuals","symmetry_checks")}
        b.v.require(len(groups["symmetry_checks"]["rows"])==64,"Diagnostic scope")
        lanes.append({"point":list(pt),**groups})
        print("VP05_203_LINEAR_INTEGRATION_LANE",json.dumps({"point":list(pt),**{k:{h:v for h,v in g.items() if h!="rows"} for k,g in groups.items()}}),flush=True)
    b.r.check_pins(pins);guard();ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_LINEAR_INTEGRATION_NOT_RETENTION","exact_rules":src["exact_rules"]+[{"target":list(k),"row":p.encode(r),"candidate_only":True} for k,r in sorted(exact.items())],"lanes":lanes,"analytic_replay_verified":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_203_LINEAR_INTEGRATION_REPORT",path,flush=True)
    print("VP05_STAGE5_203_LINEAR_INTEGRATION_NOT_RETENTION",json.dumps({"rank_after":[x["symmetry_residuals"]["rank_after"] for x in lanes],"candidate_only_after":[x["symmetry_checks"]["candidate_only_after"] for x in lanes],"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
