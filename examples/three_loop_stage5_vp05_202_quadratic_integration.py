"""Replay quadratic analytic rules and integrate into both saved diagnostic lanes."""
import json,time
from examples import three_loop_stage5_vp05_202_quadratic as q
from examples.three_loop_stage5_vp05_202_linear_integration import substitute,eliminate,enc
b=q.b;j=q.j
ROOT=q.ROOT.parent/"vp05_stage5_202_quadratic_integration"
SOURCE=q.ROOT/"report_1796955594483564600.json"
SHA="bb85cf6c34d63c95ba9ede18f2faa2efb48b63b9b0adb64e228d9cdec5f6e367"

def integrate(group,masters,residual,rules,prime,guard=lambda:None):
    before=[{tuple(k):v for k,v in x["normal"]} for x in group["rows"]]
    b.v.require(all(set(r)<=masters|residual for r in before),"Quotient scope")
    b.v.require(all(set(r)<=masters for r in rules.values()) and set(rules)<=residual,"Rule scope")
    remain=residual-set(rules)
    after=[substitute(r,rules,prime) for r in before]
    b.v.require(all(set(r)<=masters|remain for r in after),"Substitution scope")
    rb,_=eliminate(before,residual,prime,guard)
    ra,_=eliminate(after,remain,prime,guard)
    cb=sum(set(r)<=masters for r in before)
    b.v.require(rb==group["rank_after"] and cb==group["candidate_only_after"],"Baseline replay")
    return {"rank_before":rb,"rank_after":ra,"candidate_only_before":cb,"candidate_only_after":sum(set(r)<=masters for r in after),"remaining_coordinates":[list(k) for k in sorted(set().union(*(set(r) for r in after))-masters)],"rows":[{"target":x["target"],"normal":enc(r),"candidate_only":set(r)<=masters} for x,r in zip(group["rows"],after)]}

def run():
    st=time.monotonic()
    def guard():
        j.check_host()
        if time.monotonic()-st>=540:raise TimeoutError("Integration budget")
    guard();b.r.check_pins({str(SOURCE):SHA})
    receipt=b.v.load(SOURCE);pins=dict(receipt["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(receipt["status"]=="VP05_STAGE5_QUADRATIC_NOT_RETENTION" and receipt["analytic_replay_verified"] and not receipt["production_inserted"],"Quadratic receipt")
    b.v.require(pins.get(str(q.SOURCE))==q.SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Source pins")
    src=b.v.load(q.SOURCE);boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==16,"Scope")
    residual=residuals[0];keys=sorted(k for k in residual if j.cov.sector(k)==202)
    b.v.require(len(keys)==2 and not masters&residual,"Quadratic scope")
    props=q.a.old.build_family_spec("VP05_full").propagators
    b.v.require(q.a.old.digest(q.a.old.build_kernel(props))==q.a.f.e.b.c.PIN,"Kernel")
    result=q.calculate(props,keys,masters,st+540)
    b.v.require(all(result[k]==receipt[k] for k in ("records","basis","columns")) and all(x["candidate_only"] and not x["certificate"]["unresolved_pinches"] for x in result["records"]),"Analytic replay")
    exact={tuple(x["target"]):q.p.decode(x["row"]) for x in result["records"]}
    b.v.require(set(exact)==set(keys) and all(set(r)<=masters for r in exact.values()),"Candidate support")
    lanes=[]
    for lane,pt in enumerate(j.p.old.POINTS):
        old=src["lanes"][lane];b.v.require(old["point"]==list(pt),"Point scope")
        rules={k:j.p.field_row(r,pt) for k,r in exact.items()}
        groups={name:integrate(old[name],masters,residual,rules,pt[0],guard) for name in ("symmetry_residuals","symmetry_checks")}
        b.v.require(len(groups["symmetry_checks"]["rows"])==64,"Diagnostic scope")
        item={"point":list(pt),**groups};lanes.append(item)
        print("VP05_QUADRATIC_INTEGRATION_LANE",json.dumps({"point":list(pt),**{k:{h:v for h,v in g.items() if h!="rows"} for k,g in groups.items()}}),flush=True)
    b.r.check_pins(pins);guard();ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_QUADRATIC_INTEGRATION_NOT_RETENTION","exact_rules":src["exact_rules"]+result["records"],"lanes":lanes,"analytic_replay_verified":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_QUADRATIC_INTEGRATION_REPORT",path,flush=True)
    print("VP05_STAGE5_QUADRATIC_INTEGRATION_NOT_RETENTION",json.dumps({"rank_after":[x["symmetry_residuals"]["rank_after"] for x in lanes],"candidate_only_after":[x["symmetry_checks"]["candidate_only_after"] for x in lanes],"sector202_remaining":[sum(j.cov.sector(k)==202 for k in x["symmetry_residuals"]["remaining_coordinates"]) for x in lanes],"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
