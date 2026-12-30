"""Verify all nine corrected operational bases before changing the registry.

Never launches a solver or modifies existing artifacts. Historical registered
IDs are retained until this actual-host replay produces its receipt.
"""
from pathlib import Path
from collections import Counter
import hashlib
import time
from examples import three_loop_stage5_legacy_full_master_review as full
from examples import three_loop_stage5_inventory_full_master_plan as inv
from examples import three_loop_stage5_legacy_residual_union as residual
from examples.three_loop_stage5_legacy_evidence_review import Evidence, require, sha, read
from three_loop import master_basis_api as api

# old count, new count, original targets, report basename, report SHA256
PINS={
"Q02":(17,31,110,"q02_1798608862288418000","d5a355a2c5de04a1832177420470797349f7b413d62cb3c38f99511ba9b759fa"),
"Q05":(13,31,78,"q05_composite_1798614256932231900","632eff478b93a87846c213874b838dd68dabb686f917dfa6fc3b749aa3d2ce6f"),
"Q07":(25,30,71,"q07_firefly_1798615840091952100","663a48d6d976dd587e3a1cf39f16632a23372776ff674dd7cd9e9b1628d865ec"),
"Q09":(17,32,53,"q09_firefly_1798617318604224400","9597b0c8459ac77b2650b3d24eb0306d84905dd7f84b7d9122ce3f99120687a7"),
"Q12":(24,63,85,"q12_firefly_1798622606616487700","02d406c445ed2b33f9181f414246ee9087d6917d25b5093edf108feb74701d19"),
"Q17":(23,61,90,"q17_firefly_1798622731531917400","8eddbce0d3c2ea649910c0dd8f4eeb3349ae440cbc4b98aca8e77b4b78635f2c"),
"Q18":(3,36,38,"q18_firefly_1798622558989581300","4486350ee3e9ade98028a694aac9911f55d680667d3afdd1271971290973760c"),
"Q20":(1,38,39,"q20_firefly_1798622506381700000","db021f51fad5005d1e4960c2375b09e8a2a72dd1c9e742f8319b79380071a535"),
"Q22":(14,30,68,"q22_firefly_1798622861737059800","1463860a9c22ac1239f4d4dba03279ae0c89485e8119978a6008e9af15854fd6")}
PREFIX="three_loop_stage5_legacy_full_master_"

def pinned_report(e,name,h):
    p=e.pin(e.audit/name)
    require(sha(p)==h,"Report hash: "+name)
    r=read(p)
    for path,digest in r.get("evidence_sha256",{}).items():
        require(sha(e.pin(path))==digest,"Historical evidence changed: "+path)
    return r

def validate_rules(rules,targets,base):
    from sympy import QQ, sympify
    from sympy.polys.fields import field
    import re
    F,_,_=field("d,z",QQ)
    require(set(rules)==targets,"Exact rule target scope")
    terms=0
    for row in rules.values():
        require(set(row)<=base,"Noncandidate terminal")
        for value in row.values():
            require(isinstance(value,str) and re.fullmatch(r"[0-9dz()+*/^\-\s]+",value) is not None,
                    "Unexpected exact coefficient syntax")
            require(bool(F.from_expr(sympify(value))),"Zero coefficient stored")
            terms+=1
    return terms

def validate_summary(short,r):
    old,n,count,_,_=PINS[short];p=r["plan"];d=r["detail"]
    base=set(p["preferred"]);targets=set(p["residual"]);mandatory=set(p["mandatory"])
    previous=set(p["historical_registered_masters"])
    require(r["family"]==p["family"]==short+"_full"
            and r["status"]==("FULL_MASTER_CANDIDATE_COMPOSITE_VERIFIED" if short=="Q05" else "FULL_MASTER_CANDIDATE_VERIFIED")
            and r["actual_reduction_proven"] is True and not r["registry_mutated"]
            and not r["global_independence_proven"] and not r["independent_ibp_replay"]
            and p["basis_id"]==short+"_final"+str(old) and p["candidate_basis_id"]==short+"_final"+str(n)
            and len(previous)==old and previous<=base and len(base)==n
            and len(mandatory)==count+(57 if short=="Q05" else 0)
            and mandatory==base|targets and not base&targets
            and len(p["mandatory"])==len(mandatory) and len(p["preferred"])==n
            and len(p["residual"])==len(targets),"Correction summary scope")
    if short=="Q05":
        require(d["original_closed"]==47 and d["frontier_closed"]==57
                and len(d["direct_cross_matches"])==41 and d["terminal_basis_count"]==n,"Composite scope")
        terms=validate_rules(d["rules"],targets,base)
    else:
        rows=d if short=="Q02" else [d]
        require(len(rows)==(3 if short=="Q02" else 1),"Export count")
        for a in rows:
            audit=a["audit"]
            require(audit["proven"] is True and audit["explicit_rules"]==len(targets)
                    and not audit["unresolved"] and not audit["cycles"] and not audit["missing_requested_rules"],
                    "Exact closure status")
            terms=validate_rules({k:v["terms"] for k,v in audit["rules"].items()},targets,base)
        if short=="Q02":
            require([len(a["cross_seed_matches"]) for a in rows]==[0,79,79],"Q02 cross-seed scope")
        else:
            g=d["guard"]
            require(g["success"] is True and g["kira_returncode"]==0 and g["reason"]=="kira_exit"
                    and g["mirror_failures"]==0 and d["exact_set_match"] and d["count"]==n
                    and not d["missing"] and not d["extra"],"Guard/raw master identity")
            if short=="Q07": require(len(d["ordinary_direct_cross_matches"])==10,"Q07 cross-check")
    return {"old_count":old,"new_count":n,"original_targets":count,
            "verified_nonmasters":len(targets),"terminal_terms":terms}

def actual_state(e,r,p,spec,expected):
    proj=e.output/Path(r["project"]).name
    require(proj.resolve()==Path(r["project"]).resolve(),"Project scope")
    st,detail=residual.state(e,proj,p,spec)
    require(st==expected,"Actual state mismatch: "+str(proj))
    for f in (*residual.INPUTS,residual.RECEIPT,residual.LOG,"standard_guard_exit.json"):
        e.pin(proj/f)
    for f in ("master_source","form_source"):e.pin(detail[f])
    return detail

def verify_candidate(e,short,spec,legacy,inventory):
    _,_,_,name,h=PINS[short]
    r=pinned_report(e,PREFIX+name+".json",h)
    summary=validate_summary(short,r)
    p=(inv.load_plan(e,short,inventory,spec) if short in inv.SETTINGS else full.load_plan(e,short,legacy,spec))
    if short=="Q02":
        require(p==r["plan"] and full.audit_q02(e,p)==r["detail"],"Actual Q02 exports changed")
        source=e.pin(Path(p["historical_boundaries"][0]["project"])/"results"/p["family"]/"masters")
    elif short=="Q05":
        old=pinned_report(e,full.Q05_NAME,full.Q05_SHA)
        require(old["plan"]==p,"Q05 original plan")
        before=actual_state(e,old,p,spec,"REVIEW_REQUIRED")
        require(before==old["detail"],"Q05 original actual export changed")
        p=full.expand_q05_plan(p,old)
        expanded=pinned_report(e,full.Q05_EXP_NAME,full.Q05_EXP_SHA)
        require(p==r["plan"]==expanded["plan"],"Q05 expanded plan")
        after=actual_state(e,expanded,p,spec,"REVIEW_REQUIRED")
        require(after==expanded["detail"],"Q05 expanded actual export changed")
        require(full.composite_q05(before["audit"],after["audit"],set(p["preferred"]))==r["detail"],
                "Q05 composite exact replay changed")
        source=e.pin(after["master_source"])
    else:
        if short=="Q07":
            old=pinned_report(e,full.Q07_NAME,full.Q07_SHA)
            require(old["plan"]==p,"Q07 original plan")
            before=actual_state(e,old,p,spec,"REVIEW_REQUIRED")
            require(before==old["detail"],"Q07 ordinary actual export changed")
            p=full.q07_firefly_plan(p,old)
        elif short=="Q09":p={**p,"solver":"firefly"}
        require(p==r["plan"],"Correction plan mismatch")
        detail=actual_state(e,r,p,spec,"VERIFIED")
        if short=="Q07":
            base=set(p["preferred"])
            direct={k:v for k,v in before["audit"]["rules"].items() if set(v["terms"])<=base}
            detail["ordinary_direct_cross_matches"]=full.verify_q05_composition({"rules":direct},detail["audit"],base)
        require(detail==r["detail"],"Actual symbolic export changed")
        source=e.pin(detail["master_source"])
    base=set(r["plan"]["preferred"])
    require(e.masters(source,spec.family_id)==base,"Actual corrected basis set mismatch")
    return {**summary,"family":spec.family_id,"old_basis_id":r["plan"]["basis_id"],
            "proposed_basis_id":r["plan"]["candidate_basis_id"],"masters":sorted(base),
            "master_source":source.relative_to(e.root).as_posix(),"master_sha256":sha(source),
            "report":PREFIX+name+".json","report_sha256":h}

def basis_row(family,basis,masters,diagrams,source):
    require(basis.startswith(family.removesuffix("_full")+"_final")
            and len(masters)==int(basis.split("_final")[1]) and len(set(masters))==len(masters)
            and all(api.parse_integral(k)[0]==family and len(api.parse_integral(k)[1])==12 for k in masters),
            "Final proposed master identities: "+family)
    values=sorted(masters)
    return {"family":family,"basis_id":basis,"masters":values,"master_count":len(values),
            "diagram_ids":sorted(diagrams),"master_source":source,
            "normalized_set_sha256":hashlib.sha256(("\n".join(values)+"\n").encode()).hexdigest()}

def main():
    from examples import three_loop_master_basis_batch_controller as c
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop import vp03_operational_review_policy as vp03, vp05_registration_policy as vp05
    from three_loop.master_basis_batch import atomic_json
    with c._controller_lock():
        no_wsl_solver_or_guard();c._cache_registry_once()
        _,a=api._global_registry();registry=a["canonical_registry"]
        require(len(registry)==45 and sum(len(v["confirmed_diagrams"]) for v in registry.values())==72
                and not c._load_deferred()["active"],"Registry scope")
        e=Evidence(c.ROOT)
        inventory=pinned_report(e,inv.NAME,inv.SHA)
        legacy=pinned_report(e,full.NAME,full.SHA)
        require(inventory["counts"]=={"BOUND_RAW_INVENTORY_NO_EXTRA":31,"INDIVIDUALLY_REVIEWED":9,
                                      "RAW_SET_REVIEW_REQUIRED":5},"Inventory summary")
        indexed={r["family"]:r for r in inventory["families"]}
        require(set(indexed)==set(registry),"Inventory family scope")
        for f,r in indexed.items():
            require(r["basis_id"]==registry[f]["master_basis_id"],"Historical registry mismatch: "+f)
            for path,h in r["evidence_sha256"].items():
                require(sha(e.pin(path))==h,"Inventory artifact changed: "+path)
        corrected={}
        for short in PINS:
            spec=api.build_family_spec(short+"_full")
            result=verify_candidate(e,short,spec,legacy,inventory)
            corrected[spec.family_id]=result
            print("MASTER_CORRECTION_PREFLIGHT_MATCH",spec.family_id,result["old_count"],result["new_count"],
                  result["verified_nonmasters"],flush=True)
        rows=[]
        for f,entry in sorted(registry.items()):
            r=indexed[f];basis=entry["master_basis_id"]
            if f in corrected:
                x=corrected[f];masters=x["masters"];basis=x["proposed_basis_id"];source=x["master_source"]
            elif f in (vp03.FAMILY,vp05.FAMILY):
                policy=vp03 if f==vp03.FAMILY else vp05
                path=e.pin(policy.MASTER_REL)
                require(sha(path)==policy.MASTER_SHA,"VP operational basis changed")
                masters=e.masters(path,f);source=path.relative_to(e.root).as_posix()
            elif f in ("Q01_full","Q08_full","Q10_full"):
                x=next(x for x in legacy["families"] if x["family"]==f)
                masters=x["baseline_masters"];source=full.NAME
                if f=="Q01_full":
                    from examples.three_loop_stage5_registry_master_inventory import RECEIPTS
                    name,h=RECEIPTS[f];q=pinned_report(e,name,h)
                    require(set(q["plan"]["preferred"])==set(masters),"Q01 reviewed basis mismatch")
                    detail=q["detail"]
                    for k in ("master","form"):
                        require(sha(e.pin(detail[k+"_source"]))==detail[k+"_sha256"],"Q01 actual output pin")
                    source=e.pin(detail["master_source"]).relative_to(e.root).as_posix()
            else:
                require(r["status"]=="BOUND_RAW_INVENTORY_NO_EXTRA" and r["sources"],"Unreviewed family")
                x=r["sources"][0];masters=e.masters(x["path"],f)
                require(masters==set(x["masters"]),"Actual retained source mismatch")
                source=e.pin(x["path"]).relative_to(e.root).as_posix()
            rows.append(basis_row(f,basis,masters,entry["confirmed_diagrams"],source))
        require(len(rows)==45 and len({d for r in rows for d in r["diagram_ids"]})==72
                and sum(len(r["diagram_ids"]) for r in rows)==72,"Diagram coverage")
        total=sum(r["master_count"] for r in rows)
        require(total==3849 and sum(x["new_count"]-x["old_count"] for x in corrected.values())==215,
                "Basis total mismatch")
        e.unchanged()
        report=c.AUDIT_DIR/("three_loop_stage5_master_correction_preflight_"+str(time.time_ns())+".json")
        payload={"status":"MASTER_CORRECTION_PREFLIGHT_VERIFIED_NOT_REGISTERED","registry_mutated":False,
                 "solver_executed":False,"global_independence_proven":False,"independent_ibp_replay":False,
                 "inventory_sha256":inv.SHA,"corrected":corrected,"families":rows,"registered_families":45,
                 "registered_diagrams":72,"proposed_master_count_family_sum":total,
                 "evidence_sha256":e.pins}
        atomic_json(report,payload)
        print("MASTER_CORRECTION_PREFLIGHT_REPORT",str(report),flush=True)
        print("MASTER_CORRECTION_PREFLIGHT_VERIFIED 9/9 corrections; 45/45 families; 72/72 diagrams; 3849 family-summed masters; registry unchanged",flush=True)
if __name__=="__main__":main()
