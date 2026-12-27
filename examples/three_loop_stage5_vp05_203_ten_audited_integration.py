"""Compose ten independently audited conditional exact VP05 rules.
Two historical modular diagnostic lanes are checked separately, not promoted
to exact target reductions or production closure evidence.
"""
import sys
import time
from pathlib import Path
from examples.three_loop_stage5_vp05_203_audited_integration import (
    ROOT, AUDIT, AUDIT_SHA, HYBRID, HYBRID_SHA, FREE, load_pin, require, integrate)
from examples.three_loop_stage5_vp05_203_independent_audit import (
    F, decode, encode, add_scaled, mod_value, emit)

PRIOR = ROOT/"vp05_stage5_203_audited_integration"/"report_1797640964525703800.json"
PRIOR_SHA = "1382d7a310b57b04c0b6a5541bb7480cc30af7db51daa1a8a1d3a79d0e47b6db"
UV = ROOT/"vp05_stage5_203_uv_exact_unit"/"report_1798037986743727600.json"
UV_SHA = "b3dd8cb6e741b1814ab5058d62402153a61659c037412ad342fb23113ba29bdc"
CERT = ROOT/"vp05_stage5_203_uv_independent_audit"/"report_1798387861997445800.json"
CERT_SHA = "8b43a341f791bd69e315277a44199f231ab16a8bc4e889208398cc177f48e4e9"
FOCUS = ROOT/"vp05_stage5_203_uv_focus"/"report_1797648057679603200.json"
FOCUS_SHA = "685b1b0dc4da8c575f63312402ddce80266e201392b6aafe3b414ed7f816b242"
STATUS = "VP05_TEN_AUDITED_RULES_DIAGNOSTIC_INTEGRATION_NOT_RETENTION"
FLAGS = ("production_inserted","full_closure_proven","promotion_ready")

def read_rules(records):
    out = {tuple(x["target"]):decode(x["row"]) for x in records}
    require(len(out)==len(records),"Duplicate rule target")
    return out

def compose(old, uv, masters, targets, guard=lambda:None):
    require(not masters&targets and set(old).isdisjoint(uv) and set(old)|set(uv)==targets
            and all(set(r)<=masters|set(uv) for r in old.values())
            and all(set(r)<=masters for r in uv.values()),"Exact composition scope")
    result = {k:dict(r) for k,r in uv.items()}
    for k,r in sorted(old.items()):
        guard()
        out={}
        for h,c in r.items():
            guard()
            add_scaled(out,uv.get(h,{h:F.one}),c)
        require(set(out)<=masters,"Final exact support")
        result[k]=out
    return result

def field(row,pt):
    # Historical lane order is (prime,z,d); mod_value expects (prime,d,z).
    p,z,d=pt
    vals={k:mod_value(c,(p,d,z)) for k,c in row.items()}
    return {k:v for k,v in vals.items() if v}

def validate_receipts(oldproof,cert,uv):
    require(oldproof["status"]=="VP05_INDEPENDENT_EIGHT_RULES_CONDITIONAL_EXACT_AUDIT_PASS"
            and all(oldproof[k]==7817 for k in ("normal_done","source_done","total","rank_lower_bound"))
            and oldproof["rules_checked"]==8 and oldproof["exact_quotient_source_membership"] is True
            and oldproof["input_report_sha256"]==HYBRID_SHA,"Prior exact audit")
    require(cert["status"]=="VP05_UV_INDEPENDENT_CONDITIONAL_EXACT_AUDIT_PASS"
            and cert["done"]==cert["total"]==22413 and cert["prior_certified"]==7817
            and cert["rank_lower_bound"]==30230 and cert["rules_checked"]==2
            and cert["exact_source_span_equality"] is True and cert["input_report_sha256"]==UV_SHA
            and cert["production_inventory_sha256"]=="095a876095c2ac2574a562c18b2c1e2cf8910013961b9b696a34592d1fa2e258"
            and cert["audit_chain_sha256"]=="d3862b93a3dda931fdeeea043901d406fa544363ff4b39daecb6f41e8acffa13",
            "UV exact audit")
    require(uv["status"]=="VP05_UV_EXACT_CONSTRUCTED_PENDING_INDEPENDENT_AUDIT"
            and uv["done"]==uv["total"]==uv["added_pivots"]==22413
            and uv["prior_certified_pivots"]==7817 and uv["evidence"]==cert["evidence"],"UV construction")
    require(all(r["conditional_on_pinned_lower_and_symmetry"] is True and all(r[k] is False for k in FLAGS)
                for r in (oldproof,cert,uv)),"Conditional proof scope")

def run():
    from examples import three_loop_stage5_vp05_203_conditional_angular as g
    from examples.three_loop_stage5_vp05_202203_residual_projection import eliminate
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    start=time.monotonic()
    def guard():
        g.j.check_host()
    guard()
    oldproof=load_pin(AUDIT,AUDIT_SHA); hybrid=load_pin(HYBRID,HYBRID_SHA)
    cert=load_pin(CERT,CERT_SHA); uv=load_pin(UV,UV_SHA)
    prior=load_pin(PRIOR,PRIOR_SHA); focus=load_pin(FOCUS,FOCUS_SHA)
    validate_receipts(oldproof,cert,uv)
    require(prior["status"]=="VP05_EIGHT_AUDITED_RULES_DIAGNOSTIC_INTEGRATION_NOT_RETENTION"
            and prior["conditional_on_pinned_lower_and_symmetry"] is True
            and prior["conditional_exact_rules"]==hybrid["rules"]
            and {tuple(k) for k in prior["remaining_free_targets"]}==FREE
            and focus["status"]=="VP05_UV_FOCUSED_MODULAR_NOT_PROOF"
            and not any(focus["protected_relations"])
            and all(r[k] is False for r in (prior,hybrid,focus) for k in FLAGS),"Upstream artifacts")
    pins={}
    for r in (cert,prior,focus,hybrid):
        for k,v in r["evidence"].items():
            require(k not in pins or pins[k]==v,"Evidence conflict "+k)
            pins[k]=v
    for path,sha in ((AUDIT,AUDIT_SHA),(HYBRID,HYBRID_SHA),(CERT,CERT_SHA),(UV,UV_SHA),
                     (PRIOR,PRIOR_SHA),(FOCUS,FOCUS_SHA),(g.SOURCE,g.SHA),
                     (g.j.s.lower.SOURCE,g.j.s.lower.SHA)):
        k=str(path)
        require(k not in pins or pins[k]==sha,"Source pin conflict "+k)
        pins[k]=sha
    g.b.r.check_pins(pins);guard()
    src=load_pin(g.SOURCE,g.SHA); boundary=load_pin(g.j.s.lower.SOURCE,g.j.s.lower.SHA)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1]
            and len(residuals[0])==10 and FREE<=residuals[0],"Candidate/residual inventory")
    targets=residuals[0]
    eight=read_rules(hybrid["rules"]); two=read_rules(uv["rules"])
    require(len(eight)==8 and set(two)==FREE and all(len(r)==9 for r in two.values()),"Rule inventory")
    exact=compose(eight,two,masters,targets,guard)
    emit("VP05_TEN_EXACT_COMPOSED",rules=len(exact),candidate_masters=len(masters),elapsed_s=time.monotonic()-start)
    points=g.j.p.old.POINTS
    require(len(points)==len(prior["lanes"])==len(focus["lanes"])==2,"Lane inventory")
    lanes=[]
    for i,pt in enumerate(points):
        guard()
        a,b,c=src["lanes"][i],prior["lanes"][i],focus["lanes"][i]
        require(a["point"]==b["point"]==c["point"]==list(pt),"Lane point mismatch")
        twomod={k:field(r,pt) for k,r in two.items()}
        require(len(c["targets"])==2 and twomod=={tuple(x["target"]):{tuple(k):v for k,v in x["normal"]} for x in c["targets"]},"UV field agreement")
        oldmod={k:field(r,pt) for k,r in eight.items()}
        fullmod={k:field(r,pt) for k,r in exact.items()}
        groups={}
        for name in ("symmetry_residuals","symmetry_checks"):
            old=integrate(a[name],masters,targets,oldmod,pt[0],eliminate,guard)
            require(old==b[name],"Eight-rule diagnostic replay")
            via=integrate(b[name],masters,FREE,twomod,pt[0],eliminate,guard)
            direct=integrate(a[name],masters,targets,fullmod,pt[0],eliminate,guard)
            require(via["rows"]==direct["rows"] and via["rank_after"]==direct["rank_after"]==0
                    and not direct["remaining_coordinates"],"Sequential/direct diagnostic agreement")
            groups[name]=direct
        require(b["symmetry_residuals"]["rank_after"]==2
                and b["symmetry_checks"]["candidate_only_after"]==40
                and len(groups["symmetry_checks"]["rows"])==groups["symmetry_checks"]["candidate_only_after"]==64,
                "Diagnostic coverage")
        lanes.append({"point":list(pt),**groups})
        emit("VP05_TEN_RULES_LANE",point=list(pt),residual_rank=0,diagnostic_candidate_only=64)
    g.b.r.check_pins(pins);guard()
    dest=ROOT/"vp05_stage5_203_ten_audited_integration";dest.mkdir(exist_ok=True)
    path=dest/f"report_{time.time_ns()}.json"
    g.j.cov.save_report(path,{"status":STATUS,"conditional_exact_rules":[{"target":list(k),"row":encode(r)} for k,r in sorted(exact.items())],
        "masters":[list(k) for k in sorted(masters)],"remaining_free_targets":[],"lanes":lanes,
        "conditional_on_pinned_lower_and_symmetry":True,"diagnostics_exact_proven":False,
        "production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    emit(STATUS,path=str(path),exact_rules=10,diagnostic_candidate_only=[64,64],residual_rank=[0,0],elapsed_s=time.monotonic()-start)

if __name__=="__main__":
    run()
