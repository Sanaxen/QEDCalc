"""Aggregate the complete S target evidence, without asserting seed retention.

Read-only over existing evidence. The 78 union-target slice is not a complete
seed cone. Preserve the separate standard Stage4/5 promotion gates.
"""
import collections
import json
import sys
import time
from pathlib import Path
from examples import three_loop_stage5_vp05_remaining_final_upper_exact as final
from examples import three_loop_stage5_vp05_exact_checkpoint_parse as parser
from examples import three_loop_stage5_vp05_remaining_last_two_focused as focused
from examples.three_loop_stage5_vp05_205_integrated_review import image
from examples.three_loop_stage5_vp05_remaining_top_batch import read_rules
from examples.three_loop_stage5_vp05_remaining_final_upper_exact_resume import PROOF_HASHES

STATUS="VP05_GLOBAL_CLOSURE_PREAUDIT_NOT_RETENTION"
UPPER_SHA="6111edab1b6301f9e1c6bfc8a3d207f124ce81b4b718b207c189cfc9423e8177"
UPPER_NAME="report_1798580491031528800.json"
COUNTS={202:3,203:5,204:4,205:9,206:2,207:4,228:2,229:15,230:8,231:5,234:2,237:9,238:6,239:4}
F=final.F
require=final.require

def exact_decode(items):
    out={tuple(k):parser.F.field.new(*parser.pair(v)) for k,v in items}
    require(len(out)==len(items) and all(out.values()),"Duplicate/zero coefficient")
    return out

def upper_rule(r,diff,masters):
    require(r["status"]==final.STATUS and r["top"]==237 and r["upper"] is True
        and r["code_sha256"] in PROOF_HASHES and r["solver_sha256"]==final.SOLVER_CODE
        and r["query"]==[[list(final.TARGETS[237][0]),"1"]]
        and all(r[k] is True for k in ("certificate_complete","source_replay_verified","independent_exact_combination_verified",
            "candidate_only","exact_opposite_coefficients_verified","conditional_on_pinned_substitutions"))
        and all(r[k] is False for k in ("production_inserted","full_closure_proven","promotion_ready"))
        and r["composition_error"] is None and r["samples"]==r["upper_samples"]==[True,True]
        and tuple(tuple(x) for x in r["sample_points"])==final.POINTS
        and r["sampled_candidate_relations"]==[0,0]
        and r["difference_receipt_sha256"]==final.EXACT_REPORTS[237][1]
        and r["sector238_receipt_sha256"]==final.EXACT_REPORTS[238][1],"Final upper receipt")
    n=21736
    require(r["source_count"]==r["support"]==len(r["sources"])==len(r["weights"])==n
        and len(r["block_sizes"])==1432 and sum(r["block_sizes"])==n and min(r["block_sizes"])>0
        and max(r["block_sizes"])==8273,"Upper source inventory")
    require({x["index"] for x in r["sources"]}==set(range(n)) and all(x["kind"]=="upper" for x in r["sources"])
        and {tuple(k) for k,c in r["weights"]}=={(i,) for i in range(n)}
        and all(isinstance(c,str) and c not in ("","0") for k,c in r["weights"]),"Upper weights")
    require(all(x["reference"]["kind"]=="ibp" and r["evidence"].get(x["reference"]["source_path"])==x["reference"]["source_sha256"] for x in r["sources"]),"Upper raw source pins")
    upper=exact_decode(r["upper_exact_remainder"]);rule=exact_decode(r["exact_rule"])
    got,c=final.compose_upper(upper,diff,masters)
    require(len(upper)==23 and len(rule)==21 and got==rule and set(rule)<=masters
        and c==parser.F.field.new(*parser.pair(r["difference_multiplier"])),"Independent upper composition")
    return rule

def add(rules,labels,k,row,label,masters):
    k=tuple(k)
    require(len(k)==12 and set(row)<=masters,"Nonmaster support "+label)
    if k in masters:require(row=={k:F.one},"Protected candidate")
    if k in rules:require(rules[k]==row,"Conflicting rules "+str(k))
    rules[k]=row
    labels.setdefault(k,[]).append(label)

def exact_result(x,masters):
    require(all(x[k] is True for k in ("certificate_complete","source_replay_verified","independent_exact_combination_verified","candidate_only"))
        and x["samples"]==[True,True] and not x["candidate_relations"] and 0<x["support"]<=x["source_count"],"Exact target receipt")
    row=exact_decode(x["exact_rule"]);require(set(row)<=masters,"Exact target support")
    return tuple(x["target"]),row

def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_master_basis_candidate_closure as cc
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    root=link.ROOT
    started=time.monotonic()
    w.j.check_host()
    pins={}
    def pin(path,h):
        p=link.bind(pins,path,h)
        return p
    def receipt(path,sha):
        p=pin(path,sha)
        with p.open(encoding="utf-8") as f:r=json.load(f)
        for path,h in r.get("evidence",{}).items():
            q=Path(path).resolve()
            require(q.is_relative_to(root.resolve()),"Evidence scope")
            require(str(q) not in pins or pins[str(q)]==h,"Evidence hash conflict")
            pins[str(q)]=h
        return r
    def load(folder,name,sha):
        return receipt(root/folder/name,sha)
    manifest=receipt(link.MANIFEST,link.MANIFEST_SHA)
    bound=receipt(link.BOUND,link.BOUND_SHA)
    masters=link.keys(manifest["candidate_masters"])
    require(len(masters)==63 and link.keys(manifest["closure_targets"])==masters
        and manifest["union_target_count"]==530,"Master/union manifest")
    unionpath=link.bind(pins,manifest["source_union_target_file"])
    union=link.keys(cc._read_integrals(unionpath,"VP05_full"))
    mandatory={k for k in union if link.sector(k) in COUNTS}
    require(len(union)==530 and len(mandatory)==78 and collections.Counter(map(link.sector,mandatory))==COUNTS,
        "Mandatory target inventory")
    old=load("vp05_stage5_205_integrated_review","report_1798423038484448100.json",final.INTEGRATED_SHA)
    affine=load("vp05_stage5_local_affine_target_review","report_1798423665720206700.json",final.AFFINE_SHA)
    require({link.key(x["target"]) for x in old["targets"]}==union and len(old["targets"])==530
        and old["counts"]["s_gap_union"]==78 and old["counts"]["s_gap_uncovered"]==21,"Historical target linkage")
    rules=read_rules(link,masters,old,affine)
    labels={k:["pinned_prior_rule_or_identity"] for k in rules}
    for row in old["targets"]:
        k=tuple(row["target"])
        if row["direct_evidence_present"]:require(k in rules,"Missing original rule")
    for t in old["transfers"]:
        k=tuple(t["target"]);dst=tuple(t["known_target"]);i=t["map_index"]
        p=old["maps"][i]["permutation"]
        require(i in old["candidate_preserving_maps"] and sorted(p)==list(range(12))
            and {image(j,p) for j in masters}==masters and image(k,p)==dst and dst in rules,"Pinned permutation")
        inv=[p.index(j) for j in range(12)]
        add(rules,labels,k,{image(j,inv):c for j,c in rules[dst].items()},"pinned_global_permutation",masters)
    missing=mandatory-set(rules)
    expected={tuple(x["target"]) for x in affine["records"] if x["proof"] is None}
    require(len(expected)==20 and missing==expected and len(mandatory&set(rules))==58,"Initial 58/78 scope")
    print("VP05_GLOBAL_PREAUDIT_BASELINE",58,78,flush=True)
    cert=load("vp05_stage5_remaining_206_exact_certificate","report_1798497390726548000.json",final.CERT_SHA)
    k,row=exact_result(cert,masters);require(k==final.TARGET206,"206 target")
    add(rules,labels,k,row,"206_exact",masters)
    del cert
    r=load("vp05_stage5_remaining_230_exact_certificate","report_1798499383555857100.json",final.SHA)
    require(r["completed_targets"]==2,"230 two")
    for x in r["results"]:
        k,row=exact_result(x,masters);require(k in expected and link.sector(k)==230,"230 target");add(rules,labels,k,row,"230_exact",masters)
    del r
    r=load("vp05_stage5_remaining_230_final_exact_certificate","report_1798501530816680000.json",final.FINAL_SHA)
    require(r["completed_targets"]==3,"230 three")
    for x in r["results"]:
        k,row=exact_result(x,masters);require(k in expected and link.sector(k)==230,"230 final target");add(rules,labels,k,row,"230_final_exact",masters)
    del r
    r=load("vp05_stage5_remaining_229_final_exact_certificate","report_1798505508800965100.json",final.FINAL229_SHA)
    rows=focused.checked_rules(r,masters,{k for k in expected if link.sector(k)==229})
    for x in r["proof_artifacts"]:pin(x["path"],x["sha256"])
    for k,row in rows.items():
        if k in expected:add(rules,labels,k,row,"229_exact",masters)
    del r,rows
    r=load("vp05_stage5_remaining_237_three_exact_certificate",final.CERT237_REPORT,final.CERT237_SHA)
    rows=focused.verify_237_receipt(r,masters)
    for x in r["proof_artifacts"]:pin(x["path"],x["sha256"])
    for k,row in rows.items():
        if k in expected:add(rules,labels,k,row,"237_exact",masters)
    del r,rows
    for sec in (238,237):
        name,sha=final.EXACT_REPORTS[sec]
        r=load("vp05_stage5_remaining_generic_exact_blocks",name,sha)
        row=final.validate_exact(r,sec,masters)
        if sec==238:add(rules,labels,final.TARGETS[238][0],row,"238_exact",masters)
        else:diff=row
        del r
    w.j.check_host()
    r=load("vp05_stage5_remaining_final_upper_exact",UPPER_NAME,UPPER_SHA)
    row=upper_rule(r,diff,masters)
    add(rules,labels,final.TARGETS[237][0],row,"237_final_exact",masters)
    del r
    require(mandatory<=set(rules) and {k for k in expected if any(label.endswith("exact") for label in labels.get(k,[]))}==expected,"78 target coverage")
    # Check every retained path/hash, not merely the flags on the final receipt.
    w.b.r.check_pins(pins)
    sectors=[]
    for s,n in sorted(COUNTS.items()):
        keys={k for k in mandatory if link.sector(k)==s}
        sectors.append(dict(sector=s,required=n,covered=len(keys&set(rules)),formal_retention=False))
    obligations=bound["obligations"]
    require(len(obligations)==78 and len(bound["s_remaining"])==14,"Boundary obligation inventory")
    records=[dict(target=k,sector=link.sector(k),proof_sources=labels.get(k,[]),
        rule=final.encode(rules[k]) if k in rules else None) for k in sorted(union)]
    dest=root/"vp05_stage5_global_closure_preaudit";dest.mkdir(exist_ok=True)
    path=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(path,dict(status=STATUS,master_count=63,mandatory_target_count=78,mandatory_covered=78,
        union_target_count=530,union_covered=len(union&set(rules)),union_unlinked=[k for k in sorted(union-set(rules))],
        sectors=sectors,targets=records,boundary_obligations=obligations,standard_gates=bound["gates"],
        evidence=pins,full_closure_proven=False,promotion_ready=False,production_inserted=False,
        formal_s_retention=0,conditional_on_pinned_substitutions=True))
    print(STATUS,json.dumps(dict(mandatory_covered=78,union_covered=len(union&set(rules)),
        formal_s_retention=0,elapsed_s=time.monotonic()-started,path=str(path))),flush=True)

if __name__=="__main__":run()
