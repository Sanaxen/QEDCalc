"""Accept the pinned independent audit and substitute eight conditional exact
rules into the two existing diagnostic quotient lanes. No production writes."""
import hashlib
import json
import time
from pathlib import Path

ROOT = Path("output")
AUDIT = ROOT/"vp05_stage5_203_independent_audit_source_corrected"/"report_1797639645554614300.json"
AUDIT_SHA = "77be13447ef0d9e103cfda6265f2298682739d79346b0e195c08c4e1e524a8e8"
HYBRID = ROOT/"vp05_stage5_203_hybrid"/"report_1797465071764375600.json"
HYBRID_SHA = "de6b0678922ea6d0c3617d07b464280db12553e02d1294c0486d5de7df81d2a2"
COUPLED = ROOT/"vp05_stage5_203_coupled_audit"/"report_1797117962969959100.json"
COUPLED_SHA = "dc64ebe70b96a9a27d0fd120f846d83f73a18acb05a4dcc5dbeeb258a917e9e2"
FREE = {(1,1,-1,1,0,-1,1,1,0,0,0,0),(1,1,-1,1,0,0,1,2,0,0,0,0)}

def require(ok, why):
    if not ok:
        raise RuntimeError(why)

def load_pin(path, sha):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==sha, f"Pin mismatch: {path}")
    return json.loads(raw)

def integrate(group, masters, residuals, rules, prime, eliminate, guard):
    remain=residuals-set(rules)
    require(set(rules)<=residuals and all(set(r)<=masters|remain for r in rules.values()),"Rule support")
    before=[]; after=[]
    for record in group["rows"]:
        guard()
        row={tuple(k):v for k,v in record["normal"]}
        require(len(row)==len(record["normal"]) and set(row)<=masters|residuals and all(type(v) is int and 0<v<prime for v in row.values()),"Input row scope")
        out={}
        for k,c in row.items():
            for h,v in rules.get(k,{k:1}).items():
                n=(out.get(h,0)+c*v)%prime
                if n:out[h]=n
                else:out.pop(h,None)
        require(set(out)<=masters|remain,"Output row scope")
        before.append(row);after.append(out)
    rb,_=eliminate(before,residuals,prime,guard)
    ra,_=eliminate(after,remain,prime,guard)
    cb=sum(set(r)<=masters for r in before)
    require(rb==group["rank_after"] and cb==group["candidate_only_after"],"Baseline mismatch")
    return {"rank_before":rb,"rank_after":ra,"candidate_only_before":cb,
            "candidate_only_after":sum(set(r)<=masters for r in after),
            "remaining_coordinates":[list(k) for k in sorted(set().union(*(set(r) for r in after))-masters)],
            "rows":[{"target":x["target"],"normal":[[list(k),v] for k,v in sorted(r.items())],"candidate_only":set(r)<=masters,
                     "free_support":[list(k) for k in sorted(set(r)-masters)]} for x,r in zip(group["rows"],after)]}

def run():
    from examples import three_loop_stage5_vp05_203_conditional_angular as g
    from examples.three_loop_stage5_vp05_202203_residual_projection import eliminate
    start=time.monotonic()
    def guard():
        g.j.check_host()
        require(time.monotonic()-start<540,"Integration budget")
    guard()
    audit=load_pin(AUDIT,AUDIT_SHA); hybrid=load_pin(HYBRID,HYBRID_SHA)
    coupled=load_pin(COUPLED,COUPLED_SHA)
    require(audit["status"]=="VP05_INDEPENDENT_EIGHT_RULES_CONDITIONAL_EXACT_AUDIT_PASS"
            and all(audit[k]==7817 for k in ("normal_done","source_done","total","rank_lower_bound"))
            and audit["rules_checked"]==8 and audit["exact_quotient_source_membership"] is True
            and audit["conditional_on_pinned_lower_and_symmetry"] is True
            and audit["input_report_sha256"]==HYBRID_SHA,"Independent proof scope")
    require(all(r[k] is False for r in (audit,hybrid,coupled) for k in ("production_inserted","full_closure_proven","promotion_ready")),"Artifact state")
    require(hybrid["status"]=="VP05_HYBRID_COMPLETE_PENDING_INDEPENDENT_AUDIT" and hybrid["done"]==hybrid["total"]==7817
            and not hybrid["unresolved"],"Hybrid scope")
    src=load_pin(g.SOURCE,g.SHA);pins=dict(hybrid["evidence"])
    require(pins.get(str(g.SOURCE))==g.SHA and pins.get(str(g.j.s.lower.SOURCE))==g.j.s.lower.SHA,"Source pins")
    pins.update({str(AUDIT):AUDIT_SHA,str(HYBRID):HYBRID_SHA,str(COUPLED):COUPLED_SHA})
    g.b.r.check_pins(pins)
    boundary=load_pin(g.j.s.lower.SOURCE,g.j.s.lower.SHA)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    rs=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    require(len(masters)==63 and len(rs)==2 and rs[0]==rs[1] and len(rs[0])==10 and not masters&rs[0],"Baseline scope")
    residuals=rs[0]
    exact={tuple(x["target"]):g.p.decode(x["row"]) for x in hybrid["rules"]}
    require(len(exact)==len(hybrid["rules"])==8 and set(exact)==residuals-FREE and FREE<=residuals
            and all(set(r)<=masters|FREE for r in exact.values()),"Eight rule support")
    lanes=[]
    for i,pt in enumerate(g.j.p.old.POINTS):
        guard()
        old=src["lanes"][i]; prior=coupled["lanes"][i]
        require(old["point"]==prior["point"]==list(pt),"Point mismatch")
        rules={k:g.j.p.field_row(r,pt) for k,r in exact.items()}
        # The independent exact proof is pinned above; two-field agreement
        # here is a separate check of downstream substitution convention.
        prior_rules={tuple(x["target"]):{tuple(k):v for k,v in x["normal"]} for x in prior["records"]}
        require(set(prior_rules)==residuals and all(prior_rules[k]==r for k,r in rules.items()),"Prior field normal mismatch")
        groups={name:integrate(old[name],masters,residuals,rules,pt[0],eliminate,guard) for name in ("symmetry_residuals","symmetry_checks")}
        require(groups["symmetry_residuals"]["rank_before"]==10 and groups["symmetry_residuals"]["rank_after"]==2
                and len(groups["symmetry_checks"]["rows"])==64 and groups["symmetry_checks"]["candidate_only_before"]==36,"Diagnostic scope")
        lanes.append({"point":list(pt),**groups})
        print("VP05_AUDITED_INTEGRATION_LANE",json.dumps({"point":list(pt),**{k:{h:v for h,v in grp.items() if h!="rows"} for k,grp in groups.items()}}),flush=True)
    g.b.r.check_pins(pins);guard()
    dest=ROOT/"vp05_stage5_203_audited_integration";dest.mkdir(exist_ok=True)
    path=dest/f"report_{time.time_ns()}.json"
    g.j.cov.save_report(path,{"status":"VP05_EIGHT_AUDITED_RULES_DIAGNOSTIC_INTEGRATION_NOT_RETENTION",
        "conditional_exact_rules":hybrid["rules"],"remaining_free_targets":[list(k) for k in sorted(FREE)],"lanes":lanes,
        "conditional_on_pinned_lower_and_symmetry":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_AUDITED_INTEGRATION_REPORT",path,flush=True)
    print("VP05_EIGHT_AUDITED_RULES_DIAGNOSTIC_INTEGRATION_NOT_RETENTION",json.dumps({
        "rank_after":[x["symmetry_residuals"]["rank_after"] for x in lanes],
        "candidate_only_after":[x["symmetry_checks"]["candidate_only_after"] for x in lanes],
        "elapsed_s":time.monotonic()-start}),flush=True)

if __name__=="__main__":
    run()
