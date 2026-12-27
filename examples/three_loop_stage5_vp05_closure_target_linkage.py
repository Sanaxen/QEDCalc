"""Read-only target/proof linkage for VP05; no retention/promotion inference."""
import collections
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from examples.three_loop_stage5_vp05_203_independent_audit import decode
from examples.three_loop_stage5_vp05_203_audited_integration import require, load_pin

ROOT=Path("output")
TEN=ROOT/"vp05_stage5_203_ten_audited_integration"/"report_1798402602133427400.json"
TEN_SHA="6bdc99586bddc34b5ac1184252ea8a497ac877ad1cf787c77e92c062dad5b20a"
BOUND=ROOT/"vp05_stage5_boundary_review"/"summary.json"
BOUND_SHA="cfaec0abb88476392f81d38ca4a7586673784672882e5a4cdb6af6a5dfbf55f9"
AUD=ROOT/"three_loop_integral_family_audit"
MANIFEST=AUD/"three_loop_vp05_full_masters_r8s3d0_candidate_r8s5d2_closure_manifest.json"
MANIFEST_SHA="f64d1c98d73c221ce9d9ba990a9078388edf01caa8aa0d066d10fc2226e83a37"
SAVED=ROOT/"vp05_boundary_exact44"/"report_1795824908682072200.json"
SAVED_SHA="f2825c2810aa9dc1eed9b7772191d96fee188415bdda3ac1124085ccc536f93c"
PREFLIGHT=AUD/"three_loop_stage5_vp05_preflight_1796593826462777000.json"
PREFLIGHT_SHA="c38aaac24a2355bad68cf857d15395affa07ef0de63ffd242b97b5db23ec9d1f"
PARENT=ROOT/"vp05_stage5_202203_parent_affine"/"report_1796816194363796400.json"
PARENT_SHA="75ca481ec795362dfaa36de71e962c7f04fd0b3e4e7c3f369824ee78c15dca7f"
QUAD=ROOT/"vp05_stage5_203_quadratic_integration"/"report_1797024939032938600.json"
QUAD_SHA="805c50ee487916974b4813f8f469333277d5d19f334550746154deb1cf7c8241"
GAPS={202,203,204,205,206,207,228,229,230,231,234,237,238,239}
STATUS="VP05_CLOSURE_TARGET_LINKAGE_NOT_RETENTION"

def key(value):
    if isinstance(value,str):
        m=re.fullmatch(r"VP05_full\s*\[\s*(-?\d+(?:\s*,\s*-?\d+){11})\s*\]",value.strip())
        require(m is not None,"Invalid integral "+value)
        value=[int(x) for x in m[1].split(",")]
    require(len(value)==12 and all(type(x) is int for x in value),"Integral indices")
    return tuple(value)

def keys(values):
    out={key(x) for x in values}
    require(len(out)==len(values),"Duplicate integral")
    return out

def sector(k):
    return sum(1<<i for i,v in enumerate(k) if v>0)

def rows_for_targets(targets, masters, evidence, diagnostics):
    return [{"target":list(k),"sector":sector(k),"candidate_identity":k in masters,
             "direct_exact_evidence":sorted(evidence.get(k,[])),
             "two_point_diagnostic":k in diagnostics,
             "direct_evidence_present":k in masters or bool(evidence.get(k))}
            for k in sorted(targets)]

def scoped(path):
    p=Path(path).resolve()
    require(p.is_relative_to(ROOT.resolve()) and p.is_file(),"Artifact scope "+str(p))
    return p

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def bind(pins,path,expected=None):
    path=scoped(path)
    v=sha(path)
    require(expected is None or v==expected,"Hash mismatch "+str(path))
    require(str(path) not in pins or pins[str(path)]==v,"Evidence conflict "+str(path))
    pins[str(path)]=v
    return path

def run():
    from examples import three_loop_stage5_vp05_203_conditional_angular as g
    from examples import three_loop_master_basis_candidate_closure as cc
    from examples.three_loop_stage5_vp05_203_ten_audited_integration import read_rules
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    started=time.monotonic()
    g.j.check_host()
    ten=load_pin(TEN,TEN_SHA);bound=load_pin(BOUND,BOUND_SHA);manifest=load_pin(MANIFEST,MANIFEST_SHA)
    parent=load_pin(PARENT,PARENT_SHA);quad=load_pin(QUAD,QUAD_SHA)
    saved=load_pin(SAVED,SAVED_SHA);pre=load_pin(PREFLIGHT,PREFLIGHT_SHA)
    pins=dict(ten["evidence"])
    for p,h in ((TEN,TEN_SHA),(BOUND,BOUND_SHA),(MANIFEST,MANIFEST_SHA),(PARENT,PARENT_SHA),(QUAD,QUAD_SHA),(SAVED,SAVED_SHA),(PREFLIGHT,PREFLIGHT_SHA)):
        bind(pins,p,h)
    for p,h in saved["inputs"].items():bind(pins,p,h)
    g.b.r.check_pins(pins)
    require(ten["status"]=="VP05_TEN_AUDITED_RULES_DIAGNOSTIC_INTEGRATION_NOT_RETENTION"
            and ten["conditional_on_pinned_lower_and_symmetry"] is True and not ten["remaining_free_targets"]
            and all(ten[k] is False for k in ("diagnostics_exact_proven","production_inserted","full_closure_proven","promotion_ready")),"Ten receipt")
    require(bound["status"]=="VP05_STAGE5_BOUNDARY_REVIEW_NOT_PROMOTION" and len(bound["obligations"])==78,"Boundary receipt")
    masters=keys(ten["masters"])
    require(len(masters)==63 and manifest["family"]=="VP05_full" and manifest["candidate_master_count"]==63
            and keys(manifest["candidate_masters"])==keys(manifest["closure_targets"])==masters
            and manifest["closure_target_count"]==63 and manifest["union_target_count"]==530,"Manifest scope")
    # Follow exact paths embedded in the already pinned manifest, not glob/mtime.
    up=bind(pins,manifest["source_union_target_file"])
    ua=bind(pins,manifest["union_reduction_audit"])
    cp=bind(pins,manifest["candidate_master_file"])
    union=keys(cc._read_integrals(up,"VP05_full"))
    legacy_candidates=keys(cc._read_integrals(cp,"VP05_full"))
    u=json.loads(ua.read_text(encoding="utf-8"))
    require(len(union)==530 and u["family"]=="VP05_full" and u["mandatory_target_count"]==530
            and u["audit_pass"] is True and Path(u["source_target_file"]).resolve()==up
            and Path(u["candidate_master_copy"]).resolve()==cp,"Historical union link")
    require(pre["status"]=="VP05_STAGE5_PREFLIGHT_NOT_CLOSURE" and keys(pre["candidate_masters"])==masters
            and keys(pre["legacy_candidate_masters"])==legacy_candidates,"Pinned legacy candidate scope")
    audit_candidates=keys(u["candidate_masters"])
    require(len(legacy_candidates)==len(audit_candidates)==63,"Historical union candidate count")
    # Legacy basis exchange and refinement are reviewable, not assumed equal.
    ancestry={"union_audit":str(ua),"stage":u.get("stage"),"legacy_only":[list(k) for k in sorted(legacy_candidates-masters)],
              "manifest_only":[list(k) for k in sorted(masters-legacy_candidates)],
              "audit_only_vs_manifest":[list(k) for k in sorted(audit_candidates-masters)],
              "manifest_only_vs_audit":[list(k) for k in sorted(masters-audit_candidates)]}
    for field in ("refined_from_closure_audit","refined_from_master_source"):
        if u.get(field):ancestry[field]=str(bind(pins,u[field]))
    evidence=collections.defaultdict(list)
    def add(k,r,source):
        k=key(k)
        require(set(r)<=masters,"Noncandidate exact support "+source)
        if k in masters:require(len(r)==1 and r.get(k)==1,"Nonidentity candidate rule")
        if source not in evidence[k]:evidence[k].append(source)
    rules=read_rules(ten["conditional_exact_rules"])
    require(len(rules)==10 and not masters&set(rules),"Ten rules")
    for k,r in rules.items():add(k,r,"ten_independently_audited_conditional")
    require(parent["status"]=="VP05_STAGE5_PARENT_AFFINE_NOT_RETENTION" and parent["integrated_rule_count"]==139
            and quad["status"]=="VP05_STAGE5_203_QUADRATIC_INTEGRATION_NOT_RETENTION" and quad["exact_algebra_replayed"] is True,"Prior rule scope")
    require(len(parent["integrated_rules"])==139,"Parent rule inventory")
    for k,r in parent["integrated_rules"]:add(k,decode(r),"pinned_parent_exact_rules")
    for item in quad["exact_rules"]:add(item["target"],decode(item["row"]),"pinned_analytic_exact_rules")
    for k,r in quad["auxiliary_exact_rules"]:add(k,decode(r),"pinned_analytic_auxiliary_rules")
    require(saved["status"]=="VP05_BOUNDARY_202203_EXACT_NOT_CLOSURE" and saved["ready"]==len(saved["results"])==418
            and not saved["deferred"] and saved["stop_reason"] is None,"Saved certificate inventory")
    certkeys=set()
    for item in saved["results"]:
        k=key(item["exponents"]);path=bind(pins,item["path"],item["sha256"])
        cert=json.loads(path.read_text(encoding="utf-8"))
        require(cert["key"]==item["key"] and cert["full_closure_proven"] is False,"Saved certificate scope")
        # Compare physical target and support from the already audited receipt.
        # No new source replay or assumption of unique physical key.
        add(k,decode(cert["candidate_remainder"]),"saved_202203:"+str(path))
        certkeys.add(k)
    diagnostics=[]
    for lane in ten["lanes"]:
        grp=lane["symmetry_checks"];rows=grp["rows"]
        require(len(rows)==grp["candidate_only_after"]==64 and grp["rank_after"]==0
                and all(x["candidate_only"] and not x["free_support"] and {key(k) for k,v in x["normal"]}<=masters for x in rows),"Diagnostic scope")
        diagnostics.append(keys([x["target"] for x in rows]))
    require(len(diagnostics)==2 and diagnostics[0]==diagnostics[1],"Diagnostic agreement")
    diagnostics=diagnostics[0]
    obligations=bound["s_remaining"]
    require(len(obligations)==14 and {x["sector"] for x in obligations}==GAPS,"S gaps")
    srows=[]
    for x in obligations:
        s=x["sector"];m=keys(x["candidate_targets"])
        require(x["seed"]=="r8s6d2" and not x["historical_local_evidence"] and m=={k for k in masters if sector(k)==s},"S membership")
        targets={k for k in union if sector(k)==s}
        srows.append({"sector":s,"candidate_count":len(m),"union_targets":len(targets),
                      "union_direct_evidence":sum(k in masters or k in evidence for k in targets),
                      "diagnostic_targets":sum(sector(k)==s for k in diagnostics),
                      "direct_exact_rule_keys":sum(sector(k)==s for k in evidence),
                      "retention_proven":False})
    rows=rows_for_targets(union,masters,evidence,diagnostics)
    counts={"union_total":len(rows),"candidate_identity":sum(x["candidate_identity"] for x in rows),
            "direct_exact_noncandidate":sum(not x["candidate_identity"] and bool(x["direct_exact_evidence"]) for x in rows),
            "no_direct_certificate":sum(not x["direct_evidence_present"] for x in rows),
            "diagnostic_union_overlap":len(union&diagnostics),"diagnostic_exact_evidence_overlap":len(diagnostics&set(evidence)),
            "saved_certificate_physical_keys":len(certkeys),"s_gaps":len(srows),"formal_s_retention":0}
    g.b.r.check_pins(pins);g.j.check_host()
    dest=ROOT/"vp05_stage5_closure_target_linkage";dest.mkdir(exist_ok=True)
    path=dest/f"report_{time.time_ns()}.json"
    g.j.cov.save_report(path,{"status":STATUS,"counts":counts,"targets":rows,"s_obligations":srows,"historical_ancestry":ancestry,
        "scope":"direct target evidence inventory only; conditional receipts, no new exact source replay",
        "production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print(STATUS,json.dumps({**counts,"path":str(path),"elapsed_s":time.monotonic()-started}),flush=True)

if __name__=="__main__":run()
