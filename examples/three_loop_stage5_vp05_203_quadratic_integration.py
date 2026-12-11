"""Pinned quadratic exact-domain receipt replay and sampled quotient integration."""
import json,time
from examples import three_loop_stage5_vp05_203_quadratic_domain as d
from examples.three_loop_stage5_vp05_202_quadratic_integration import integrate
o=d.original;b=o.b;j=o.j;p=o.p;s=o.s
ROOT=o.ROOT.parent/"vp05_stage5_203_quadratic_integration"
SOURCE=o.ROOT/"report_1797023870075107200.json"
SHA="2877b8930ce8ff70fda49718108ab6020205395af840800e515dea619b94431f"
def run():
    st=time.monotonic()
    def guard():
        j.check_host()
        if time.monotonic()-st>=540:raise TimeoutError("Integration budget")
    guard();b.r.check_pins({str(SOURCE):SHA})
    receipt=b.v.load(SOURCE);pins=dict(receipt["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(receipt["status"]=="VP05_STAGE5_203_QUADRATIC_EXTERNAL_NOT_RETENTION" and receipt["analytic_replay_verified"] and not receipt["production_inserted"] and not receipt["promotion_ready"] and not receipt["full_closure_proven"],"Receipt scope")
    b.v.require(pins.get(str(o.SOURCE))==o.SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Source pins")
    src=b.v.load(o.SOURCE);boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==11 and not masters&residuals[0] and len(src["exact_rules"])==9,"Scope")
    residual=residuals[0]
    targets={k for k in residual if o.undotted(k) and o.degree(k)==2}
    b.v.require(len(targets)==6 and targets=={tuple(k) for k in receipt["targets"]} and len(receipt["maps"])==16 and len(receipt["orbit_keys"])==29 and len(receipt["certificates"])==342,"Orbit scope")
    rows=[p.decode(r) for r in receipt["equations"]]
    b.v.require(len(rows)==123,"Equation scope")
    all_rules,unknown,known,rank,nrank=d.exact_solve(rows,masters)
    b.v.require(len(unknown)==70 and len(known)==7 and rank==nrank==receipt["rank"]==receipt["unknown_rank"]==61 and [list(k) for k in unknown]==receipt["unknowns"] and len(all_rules)==12,"Exact replay scope")
    exact={k:r for k,r in all_rules.items() if k in residual}
    b.v.require(len(exact)==1 and set(exact)<=targets and [[list(k),p.encode(r)] for k,r in sorted(exact.items())]==receipt["rules"],"Target rule replay")
    b.v.require(not set(all_rules)&masters and all(set(r)<=masters for r in all_rules.values()),"Candidate support")
    # Existing analytic symmetry certificate receipt is hash-pinned; this
    # stage independently repeats algebra, not the geometric derivation.
    lanes=[]
    for lane,pt in enumerate(j.p.old.POINTS):
        old=src["lanes"][lane];b.v.require(old["point"]==list(pt),"Point scope")
        rules={k:j.p.field_row(r,pt) for k,r in exact.items()}
        groups={name:integrate(old[name],masters,residual,rules,pt[0],guard) for name in ("symmetry_residuals","symmetry_checks")}
        b.v.require(len(groups["symmetry_checks"]["rows"])==64,"Diagnostic scope")
        lanes.append({"point":list(pt),**groups})
        print("VP05_203_QUADRATIC_INTEGRATION_LANE",json.dumps({"point":list(pt),**{k:{h:v for h,v in g.items() if h!="rows"} for k,g in groups.items()}}),flush=True)
    b.r.check_pins(pins);guard();ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_QUADRATIC_INTEGRATION_NOT_RETENTION","exact_rules":src["exact_rules"]+[{"target":list(k),"row":p.encode(r),"candidate_only":True} for k,r in sorted(exact.items())],"auxiliary_exact_rules":[[list(k),p.encode(r)] for k,r in sorted(all_rules.items()) if k not in exact],"lanes":lanes,"analytic_replay_verified":True,"analytic_receipt_pinned":True,"exact_algebra_replayed":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_203_QUADRATIC_INTEGRATION_REPORT",path,flush=True)
    print("VP05_STAGE5_203_QUADRATIC_INTEGRATION_NOT_RETENTION",json.dumps({"rank_after":[x["symmetry_residuals"]["rank_after"] for x in lanes],"candidate_only_after":[x["symmetry_checks"]["candidate_only_after"] for x in lanes],"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
