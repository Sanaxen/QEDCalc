"""Replay analytic rules and integrate into saved sampled quotient images, not production caches."""
import json,time
from examples import three_loop_stage5_vp05_202_sector202_linear as l
from examples.three_loop_stage5_vp05_202203_residual_projection import eliminate,enc
b=l.b;j=l.j;inv=l.inv
ROOT=inv.ROOT.parent/"vp05_stage5_202_linear_integration"
SOURCE=l.ROOT/"report_1796954339536767100.json"
SHA="5d8fc57b07c84f8e3875bd7cc0baad696127f64ff58190629309b5b490496607"

def substitute(row,rules,prime):
    out={}
    for k,c in row.items():
        for h,v in rules.get(k,{k:1}).items():
            t=(out.get(h,0)+c*v)%prime
            if t:out[h]=t
            else:out.pop(h,None)
    return out

def run():
    start=time.monotonic()
    def guard():
        j.check_host()
        if time.monotonic()-start>=540:raise TimeoutError("Integration budget")
    guard()
    b.r.check_pins({str(SOURCE):SHA})
    receipt=b.v.load(SOURCE);pins=dict(receipt["evidence"]);pins[str(SOURCE)]=SHA
    b.r.check_pins(pins)
    b.v.require(receipt["status"]=="VP05_STAGE5_SECTOR202_LINEAR_NOT_RETENTION" and receipt["analytic_replay_verified"] and not receipt["production_inserted"],"Linear receipt")
    b.v.require(pins.get(str(inv.SOURCE))==inv.SHA and pins.get(str(l.SOURCE))==l.SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Source pins")
    src=b.v.load(inv.SOURCE);inventory=b.v.load(l.SOURCE)
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residual={tuple(x["integral"]) for x in inventory["residual_coordinates"]}
    keys=[tuple(x["integral"]) for x in inventory["residual_coordinates"] if x["sector"]==202 and x["s"]==1 and x["dots"]==0]
    b.v.require(len(masters)==63 and len(residual)==20 and len(keys)==4 and set(keys)<=residual and not masters&residual,"Scope")
    props=l.a.old.build_family_spec("VP05_full").propagators
    b.v.require(l.a.old.digest(l.a.old.build_kernel(props))==l.a.f.e.b.c.PIN,"Kernel")
    records=l.calculate(props,keys,masters,start+540)
    b.v.require(records==receipt["records"] and all(x["candidate_only"] and not x["certificate"]["unresolved_pinches"] for x in records),"Analytic certificate replay")
    exact={tuple(x["target"]):l.p.decode(x["row"]) for x in records}
    b.v.require(all(set(r)<=masters for r in exact.values()),"Candidate support")
    results=[]
    for lane,pt in enumerate(j.p.old.POINTS):
        prime=pt[0]
        rules={k:j.p.field_row(r,pt) for k,r in exact.items()}
        groups={}
        for name in ("symmetry_residuals","symmetry_checks"):
            targets=src[name]
            before=[{tuple(k):v for k,v in x["normal"][lane]} for x in targets]
            b.v.require(all(set(r)<=masters|residual for r in before),"Quotient scope")
            after=[substitute(r,rules,prime) for r in before]
            remain=residual-set(keys)
            b.v.require(all(set(r)<=masters|remain for r in after),"Substitution scope")
            rb,_=eliminate(before,residual,prime,guard)
            ra,_=eliminate(after,remain,prime,guard)
            groups[name]={"rank_before":rb,"rank_after":ra,"candidate_only_before":sum(set(r)<=masters for r in before),"candidate_only_after":sum(set(r)<=masters for r in after),"remaining_coordinates":[list(k) for k in sorted(set().union(*(set(r) for r in after))-masters)],"rows":[{"target":x["target"],"normal":enc(r),"candidate_only":set(r)<=masters} for x,r in zip(targets,after)]}
        b.v.require(groups["symmetry_residuals"]["rank_before"]==20 and len(groups["symmetry_checks"]["rows"])==64,"Baseline replay")
        item={"point":list(pt),**groups};results.append(item)
        print("VP05_LINEAR_INTEGRATION_LANE",json.dumps({"point":list(pt),**{k:{h:v for h,v in g.items() if h!="rows"} for k,g in groups.items()}}),flush=True)
    b.r.check_pins(pins);guard();ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_LINEAR_INTEGRATION_NOT_RETENTION","exact_rules":records,"lanes":results,"analytic_replay_verified":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_LINEAR_INTEGRATION_REPORT",path,flush=True)
    print("VP05_STAGE5_LINEAR_INTEGRATION_NOT_RETENTION",json.dumps({"rank_after":[x["symmetry_residuals"]["rank_after"] for x in results],"candidate_only_after":[x["symmetry_checks"]["candidate_only_after"] for x in results],"elapsed_s":round(time.monotonic()-start,3)}),flush=True)
if __name__=="__main__":run()
