"""User-authorized, VP05-only operational master identification policy.

Never represents the stopped standard S job as complete, nor asserts global
IBP independence. Existing standard proof modes are unchanged.
"""
import hashlib
import json
from pathlib import Path

FAMILY="VP05_full"
BASIS="VP05_final63"
MODE="vp05-operational-nested-truncated-union-v1"
REPORT_REL=Path("output/vp05_stage5_alternative_closure_review/report_1798599332931803400.json")
REPORT_SHA="f644e6abdd5e72c9ecfea53c2dbccf409b720126714b00476fdfa447362d138c"
MASTER_SHA="788b88f3dc9dc4a945c3c0dd05434e0f41948748111bae677f20a6524fa40ae3"
MASTER_REL=Path("output/kira_vp05_full_stage5_truncated_union_r8s6d2_l2/results/VP05_full/masters")
MANIFEST_REL=Path("output/three_loop_integral_family_audit/three_loop_vp05_full_masters_r8s3d0_candidate_r8s5d2_closure_manifest.json")
MANIFEST_SHA="f64d1c98d73c221ce9d9ba990a9078388edf01caa8aa0d066d10fc2226e83a37"
AUTHORIZED_DATE="2026-12-30"
LEDGER_REL=Path("output/three_loop_integral_family_audit/three_loop_master_basis_deferred.json")
BACKUP_REL=Path("output/three_loop_integral_family_audit/three_loop_vp05_deferral_ledger_before.json")
LEDGER_SHA="0706c2c13ba251d40ca62b7d925903d0e44ab2a5ee4985477fac16f200bd485c"
LIMITATIONS={"standard_promotion_gate":False,"full_closure_proven":False,
             "global_independence_proven":False,"formal_s_retention":0}
INVENTORY={"mandatory_s_exact":78,"mandatory_s_sectors":14,"union_targets":530,
           "union_direct_links":96,"union_without_explicit_coefficient_links":434}
TRIALS={
    4:("kira_vp05_full_stage5_truncated_union_r8s6d2_l4_refine1",
       "5d29268a3c92f77c1bbc4c09cb505c2f9b8ca5b8269a1fcdc4d2a1d43384226d",
       "5530c0c8548234fecfa00e676c231449a3a47226558e2af23752f6df93bdbfdc",
       "report_1798594108813165800.json",
       "fd2886b79d84aa02ff2fee3b55a8f859056e6b66407da8b2847011db32efe9f8"),
    2:("kira_vp05_full_stage5_truncated_union_r8s6d2_l2",
       "5735624fc0841f006e49d88e497f27065bdb48e40e0cca5114d3619c58e6de1c",
       "73bebe2b2d1d21a3d1c23e3644e2b24f30f08e3fe4bb1d01e6b182f577d29c74",
       "report_1798595761855368600.json",
       "a235bafac7901f5f59a2055a6847f087b99f08a972c2602f75f8277336c0f2fc")}

def require(ok,msg):
    if not ok:raise ValueError(msg)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def read(path):return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def scoped(root,path):
    p=Path(path)
    if not p.is_absolute():p=root/p
    p=p.resolve(strict=True)
    require(p.is_file() and p.is_relative_to((root/"output").resolve()),"Artifact scope: "+str(p))
    return p

def metadata():
    return {"proof_mode":MODE,"evidence_report_sha256":REPORT_SHA,
            "master_source_sha256":MASTER_SHA,"master_source":MASTER_REL.as_posix(),
            "policy_authorized_date":AUTHORIZED_DATE,**LIMITATIONS}

def validate_summary(r):
    require(r["status"]=="VP05_ALTERNATIVE_CLOSURE_EVIDENCE_REVIEW_NOT_PROMOTION"
            and r["family"]==FAMILY and r["proposed_basis_id"]==BASIS and r["candidate_count"]==63
            and r["baseline_seed"]=="r8s3d0" and r["candidate_envelope"]=="r8s5d2"
            and r["inventory"]==INVENTORY,"Report identity or inventory")
    require(all(r[k] is True for k in ("r_historical_actual_set_match","d_guarded_isolated_actual_set_match",
                  "nested_s_actual_set_match","alternative_evidence_verified"))
            and r["expanded_sector_caps"]==200 and r["sector_local_dual_rank"]==46,"Report evidence")
    require(all(r[k] is False for k in ("alternative_policy_authorized","promotion_ready","production_inserted",
             "standard_promotion_gate","full_closure_proven","global_independence_proven"))
            and r["formal_s_retention"]==0 and r["original_standard_s_guard"]["success"] is False,
            "Historical report limitations")
    require(r["proposed_master_sha256"]==MASTER_SHA and len(r["s_trials"])==2
            and {x["l"] for x in r["s_trials"]}==set(TRIALS),"Master provenance")
    for x in r["s_trials"]:
        _,guard,log,_,report=TRIALS[x["l"]]
        require(x["actual_count"]==63 and x["missing"]==x["extra"]==0
                and x["master_sha256"]==MASTER_SHA and x["guard_sha256"]==guard
                and x["log_sha256"]==log and x["report_sha256"]==report,"Trial identity")
    require(len(r["evidence"])==2112 and all(isinstance(h,str) and len(h)==64
            and all(c in "0123456789abcdef" for c in h) for h in r["evidence"].values()),"Evidence pin inventory")

def migrated(before,stamp):
    require(before["schema_version"]==1 and set(before["active"])=={FAMILY}
            and isinstance(before["history"],list),"Original deferral ledger")
    out={**before,"active":dict(before["active"]),"history":list(before["history"])}
    old=out["active"].pop(FAMILY)
    out["history"].append({"family":FAMILY,"action":"release","previous":old,"event_time":stamp,
        "reason":"User-authorized VP05 operational nested truncated union evidence",
        "master_basis_id":BASIS,"proof_mode":MODE,"promotion_report_sha256":REPORT_SHA,
        "standard_promotion_gate":False,"global_independence_proven":False,
        "full_closure_proven":False})
    return out

def ledger_evidence(root):
    live=scoped(root,LEDGER_REL);backup=root/BACKUP_REL
    if backup.exists():
        b=scoped(root,BACKUP_REL)
        require(sha(b)==LEDGER_SHA,"Original ledger backup changed")
        before=read(b);now=read(live)
        if sha(live)!=LEDGER_SHA:
            require(bool(now["history"]),"Missing VP05 migration event")
            stamp=now["history"][-1]["event_time"]
            require(now==migrated(before,stamp),"Invalid post-VP05 ledger")
        else:require(now==before,"Ledger/backup mismatch")
        return b
    require(sha(live)==LEDGER_SHA,"Original ledger changed without preserved backup")
    return live

def verify_report(root):
    from three_loop import master_basis_api as api
    root=Path(root).resolve()
    path=scoped(root,REPORT_REL);require(sha(path)==REPORT_SHA,"Alternative report changed")
    r=read(path);validate_summary(r)
    pins={}
    for name,h in r["evidence"].items():
        p=scoped(root,name)
        if p==(root/LEDGER_REL).resolve():
            require(h==LEDGER_SHA,"Ledger pin mismatch")
            p=ledger_evidence(root)
        require(p not in pins,"Duplicate evidence path")
        require(sha(p)==h,"Evidence changed: "+str(p));pins[p]=h
    def pinned(path,h):
        p=scoped(root,path)
        require(pins.get(p)==h,"Missing/mismatched pinned file: "+str(p))
        return p
    m=pinned(MANIFEST_REL,MANIFEST_SHA)
    manifest=read(m)
    def integral_key(value):
        if isinstance(value,str):
            family,idx=api.parse_integral(value)
            require(family==FAMILY,"Manifest integral family")
        else:idx=tuple(value)
        require(len(idx)==12 and all(type(v) is int for v in idx),"Integral indices")
        return idx
    expected={integral_key(x) for x in manifest["candidate_masters"]}
    require(len(expected)==len(manifest["candidate_masters"])==63
            and {integral_key(x) for x in manifest["closure_targets"]}==expected,"Manifest candidate set")
    for x in r["s_trials"]:
        project,guard,log,report,report_sha=TRIALS[x["l"]]
        p=root/"output"/project
        mp=pinned(p/"results"/FAMILY/"masters",MASTER_SHA)
        require(scoped(root,x["master_source"])==mp,"Trial master source")
        actual=api.parse_masters_final(mp,FAMILY)
        require(len(actual)==len(set(actual))==63 and {integral_key(x) for x in actual}==expected,"Actual master identities")
        g=read(pinned(p/"standard_guard_exit.json",guard))
        require(g["success"] is True and g["reason"]=="kira_exit" and g["kira_returncode"]==0
                and g["mirror_failures"]==0,"Guard condition")
        pinned(p/"vp05_s_truncated_union.log",log)
        rp=pinned(root/"output"/"vp05_stage5_s_truncated_union"/report,report_sha)
        require(scoped(root,x["report"])==rp,"Trial report path")
    source=pinned(MASTER_REL,MASTER_SHA)
    require(scoped(root,r["proposed_master_source"])==source,"Proposed source path")
    return r,source,pins

def ready_payload(root,source):
    root=Path(root).resolve()
    return {"schema_version":1,"stage":"master_basis_promotion_ready","family":FAMILY,
            "baseline_seed":"r8s3d0","proposed_master_basis_id":BASIS,"master_count":63,
            "master_basis_source":str(source),"proof_mode":MODE,"proof_audit":str(root/REPORT_REL),
            "audit_pass":True,"registry_promotion_pending_review":True,
            "alternative_policy_authorized":True,**metadata()}

def verify_ready(root,ready,payload):
    root=Path(root).resolve()
    require(Path(ready).resolve()==(root/"output/three_loop_integral_family_audit/three_loop_vp05_full_promotion_ready.json").resolve(),
            "VP05 ready path")
    r,source,pins=verify_report(root)
    require(payload==ready_payload(root,source),"VP05 ready identity/limitations")
    pins[scoped(root,REPORT_REL)]=REPORT_SHA
    pins[scoped(root,ready)]=sha(ready)
    return {"basis_id":BASIS,"master_count":63,"proof_mode":MODE,
            "alternative_policy_authorized":True,**LIMITATIONS,
            "evidence":[{"path":str(p),"sha256":h} for p,h in pins.items()]}
