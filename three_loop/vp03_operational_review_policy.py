"""Close the VP03 finite S-boundary discrepancy with actual symbolic evidence.

This is not a proof of globally minimal or independent masters. The historical
r7s4d0 result and original promotion-ready file remain immutable.
"""
from pathlib import Path
from three_loop.vp05_registration_policy import require,sha,read,scoped

FAMILY="VP03_full"
BASIS="VP03_final17"
MODE="vp03-operational-joint-symbolic-union-v1"
REVIEW="RESOLVED_S_BOUNDARY_20_EXACT"
AUDIT=Path("output/three_loop_integral_family_audit")
REPORT_REL=AUDIT/"three_loop_stage5_vp03_residual_union_1798604247083798900.json"
REPORT_SHA="187af8b51e622821a58538ee3f91644784cf4e4cc033aabe675c8076ca578eac"
READY_REL=AUDIT/"three_loop_vp03_full_promotion_ready.json"
READY_SHA="5a580524ded298fa39fe889d3f48d5ee2db4a1b77ac24e7819715f5d17a34d42"
PROJECT=Path("output/kira_vp03_full_stage5_residual_union_r9s4d2")
MASTER_REL=PROJECT/"results/VP03_full/masters.final"
MASTER_SHA="7292d61ba73b442a4a81f7c3816acd0e743050faba9995338aa6854e0756de0f"
FORM_REL=PROJECT/"results/VP03_full/kira_mandatory.txt.inc"
FORM_SHA="c41cac6df778fac3c4bd11eea978fffdb933d748b93dfaac86165a01043e5664"
GUARD_SHA="7175f6e2f97197e8c1d43b889bd065c425dde78402e8798a0451d1c8da848296"
LOG_SHA="e74d44686a90242b23908081e52acf31ab3c4ae6e342d433dd5ede132cce9451"
INPUT_SHA="6aa9e0092d6c4b1499d8a5793444842399afcba6d8f9212ecac1128bbaf11b18"
LIMITATIONS={"standard_promotion_gate":False,"full_closure_proven":False,
             "global_independence_proven":False,"independent_ibp_replay":False}
INVENTORY={"original_union_targets":37,"expanded_union_targets":40,
           "canonical_masters":17,"original_extra_exact":20,"intermediate_exact":3,
           "cross_seed_exact_matches":20}

def metadata():
    return {"proof_mode":MODE,"operational_review":REVIEW,
            "evidence_report_sha256":REPORT_SHA,"master_source_sha256":MASTER_SHA,
            "master_source":MASTER_REL.as_posix(),"form_sha256":FORM_SHA,
            "coefficient_field":"QQ(d,z); m2=1","inventory":dict(INVENTORY),**LIMITATIONS}


def cross_seed(before,after,plan):
    """Compare both actual symbolic exports after exact intermediate substitution."""
    import sympy as sp
    from examples.three_loop_stage5_vp03_exact_union import exact_coeff
    base=set(plan["preferred"])
    targets=set(plan["original"])-base
    extra=set(plan["frontier"])
    require(len(base)==17 and len(targets)==20 and len(extra)==3
            and not extra&set(plan["original"]),"Cross-seed target scope")
    require(set(before["original_rules"])==set(after["original_rules"])==targets
            and set(after["direct_rules"])==targets|extra,"Cross-seed rule scope")
    def terms(row):
        out={}
        for t in row["terms"]:
            k=t["integral"]
            require(k not in out,"Duplicate normalized term")
            out[k]=exact_coeff(t["coefficient"])
        return out
    result=[]
    for key in sorted(targets):
        old=terms(before["original_rules"][key])
        new=terms(after["original_rules"][key])
        require(set(new)<=base and set(old)<=base|extra,"Unexpected terminal integral")
        acc={}
        for k,c in old.items():
            replacements={k:sp.Integer(1)} if k in base else terms(after["direct_rules"][k])
            require(set(replacements)<=base,"Intermediate not directly closed")
            for m,v in replacements.items():
                acc[m]=acc.get(m,sp.Integer(0))+c*v
        require(all(sp.cancel(acc.get(m,0)-new.get(m,0))==0 for m in set(acc)|set(new)),
                "Cross-seed exact mismatch: "+key)
        result.append(key)
    # Validate all 23 direct rules, including intermediate targets with zero RHS.
    for key,row in after["direct_rules"].items():
        require(set(terms(row))<=base,"Noncanonical final direct RHS: "+key)
    return result


def validate_summary(record,original):
    from examples import three_loop_stage5_vp03_residual_union as r
    d=record["detail"];g=d["guard"];a=d["audit"];old=record["source_audit"];plan=record["plan"]
    require(record["status"]=="VP03_RESIDUAL_UNION_VERIFIED" and record["state"]=="VERIFIED"
            and record["actual_reduction_proven"] is True and record["registry_mutated"] is False
            and record["global_independence_proven"] is False and record["independent_ibp_replay"] is False
            and record["coefficient_field"]=="QQ(d,z); m2=1","Residual summary identity/limitations")
    require(plan==r.expansion_plan(original,old) and len(plan["mandatory"])==40
            and len(plan["frontier"])==3 and old["covered"]==16
            and old["exported_nonmaster_rules"]==20,"Prior target scope")
    require(g["success"] is True and g["reason"]=="kira_exit" and g["kira_returncode"]==0
            and g["mirror_failures"]==0 and d["actual_count"]==17 and d["exact_set_match"] is True
            and not d["missing_masters"] and not d["extra_masters"],"Guard/master result")
    require(d["master_sha256"]==MASTER_SHA and d["form_sha256"]==FORM_SHA
            and d["guard_sha256"]==GUARD_SHA and d["log_sha256"]==LOG_SHA
            and record["input_receipt_sha256"]==INPUT_SHA,"Final output pins")
    require(a["required"]==a["covered"]==20 and a["all_extra_reduced"] is True
            and a["exported_nonmaster_rules"]==23 and not a["missing_original_rules"]
            and not a["frontier"] and len(record["evidence"])==61,"Final coverage")
    return cross_seed(old,a,plan)


def verify_report(root):
    from examples import three_loop_stage5_vp03_residual_union as r
    from three_loop import master_basis_api as api
    root=Path(root).resolve()
    report=scoped(root,REPORT_REL);require(sha(report)==REPORT_SHA,"Residual report hash")
    record=read(report)
    inv=scoped(root,AUDIT/r.j.NAME);require(sha(inv)==r.j.SHA,"Inventory pin")
    original=r.j.validate_inventory(read(inv))
    matched=validate_summary(record,original)
    pins={}
    for path,h in record["evidence"].items():
        p=scoped(root,path)
        require(p not in pins and sha(p)==h,"Historical evidence changed: "+str(p))
        pins[p]=h
    require(pins.get(scoped(root,READY_REL))==READY_SHA,"Historical ready pin")
    prior=scoped(root,AUDIT/r.NAME)
    require(pins.get(prior)==r.SHA,"Prior exact report pin")
    old=read(prior);r.validate_prior(old,original)
    prior_form=scoped(root,old["detail"]["form_source"])
    require(pins.get(prior_form)==r.FORM_SHA,"Prior actual FORM pin")
    check=r.analyze(prior_form,original["mandatory"],original["preferred"],original["mandatory"])
    require(check==record["source_audit"],"Actual prior FORM audit mismatch")
    project=root/PROJECT
    require(project.resolve()==Path(record["project"]).resolve(),"Final project identity")
    spec=api.build_family_spec(FAMILY)
    require(spec.master_basis_id==BASIS,"VP03 basis ID changed")
    state,detail=r.state(project,record["plan"],api,spec)
    require(state=="VERIFIED" and detail==record["detail"],"Actual final FORM/guard/master mismatch")
    for path,h in ((MASTER_REL,MASTER_SHA),(FORM_REL,FORM_SHA),
                 (PROJECT/"standard_guard_exit.json",GUARD_SHA),(PROJECT/r.LOG,LOG_SHA),
                 (PROJECT/r.RECEIPT,INPUT_SHA)):
        p=scoped(root,path);require(sha(p)==h,"Final output hash");pins[p]=h
    for name in r.INPUTS:
        p=scoped(root,PROJECT/name);pins[p]=sha(p)
    require(set(api.parse_masters_final(scoped(root,MASTER_REL),FAMILY))==set(original["preferred"]),
            "Actual final master identities")
    pins[report]=REPORT_SHA
    require(all(sha(p)==h for p,h in pins.items()),"Evidence changed during review")
    return record,matched,pins


def verify_ready(root,ready,payload):
    require(Path(ready).resolve()==(Path(root)/READY_REL).resolve()
            and sha(ready)==READY_SHA,"Historical VP03 ready changed")
    require(payload["family"]==FAMILY and payload["proposed_master_basis_id"]==BASIS
            and payload["master_count"]==17 and payload["audit_pass"] is True
            and payload["proof_mode"]=="stable-one-axis-baseline","Historical ready identity")
    record,matched,pins=verify_report(root)
    return {"basis_id":BASIS,"master_count":17,**metadata(),
            "cross_seed_matches":matched,
            "evidence":[{"path":str(p),"sha256":h} for p,h in pins.items()]}
