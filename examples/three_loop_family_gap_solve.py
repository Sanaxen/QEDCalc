"""Execute a specifically reviewed family gap candidate and resume synthesis.

Separate Windows supervisor for Kira; do not nest WSL under the native
kill-only projection guard. Historical sources and approved inputs are read-only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

from examples import three_loop_family_reduction_reuse as reuse
from examples import three_loop_q08_exact_reduction as guard
from examples import three_loop_projected_amplitude_archive as pa
from examples import three_loop_direct_family_batch as batch

inv,core,require=reuse.inv,reuse.core,reuse.require
APPROVED={"Q18_full":{
    "review_sha256":"9b676276a20d32fe265f1eba06f9bb70141b5409ebdb5efe260b255426194713",
    "review_digest":"7fcb2f5b5331f7fe9658970e1b522d59612318d9b2ed39a84ee53389b171dd35",
    "candidate":"output/three_loop_family_coefficient_reduction/Q18_full/1066f668ca376440e2a9e324bc0def79fa1ec62d6a628f5f0ad1669f553c5124/fresh_candidate"},
    "Q09_full":{
    "review_sha256":"e0f19089dc18b76d703aa98141807e23a65151ea8a5daad5c1c3113fd1a4b9e3",
    "review_digest":"015ba41f1707fe229ed7ea8f10a7082ff2c87b7fda9f46edd92b03925b82d3f6",
    "candidate":"output/three_loop_family_coefficient_reduction/Q09_full/c6de879b8dcd1d402b78f03ad3101fbb404ac9c8a386f35ddf0175ae9c721e22/fresh_candidate"},
    "Q05_full":{
    "review_sha256":"2b9a38aeac4b7cc65d8f82502fa303773dbb172ce9e81bbbf1f8634f38f370fb",
    "review_digest":"11010e725ebe5b754b0f882ce4425456a056dee6b989e42e5ed99f39a0d03e8e",
    "candidate":"output/three_loop_family_coefficient_reduction/Q05_full/8f1ae6b58689258a6d696048a8a181329b2cdd54c4650303baf80a72f0650645/fresh_candidate"},
    "Q22_full":{
    "review_sha256":"c75fa037a0ae04879bc4f68498410cda8dbde0b9081cf6cd4a0aa47776ee2ce3",
    "review_digest":"4510ef91e7bb378cd5dc721e5f628b6849a1f05ac356a301ac32bd90391133c6",
    "candidate":"output/three_loop_family_coefficient_reduction/Q22_full/cfdf46b597d4e2ba337ca65edfcca044ef1ad7bcbdb0c125790d683c0b9a762e/fresh_candidate"},
    "Q07_full":{
    "review_sha256":"db297a79bdc67df9681bbe723fe42686e51aea21fcbfdb8d96c4c35fad37c042",
    "review_digest":"e064dc0641066732c45385389387f810d700fb2fc8d01188cfe3efd9f75737f9",
    "candidate":"output/three_loop_family_coefficient_reduction/Q07_full/b09a2f74b3559b94a2697c23c23b174d3ba64390ce3f966509cb17757e274d29/fresh_candidate"},
    "Q10_full":{
    "review_sha256":"2c6b71135b1da0072acbc65a1c74c917a0edb3b079fcfc74dd223c7967201ba8",
    "review_digest":"8dbee482e350362c44ab993de6a62f96773c2ee8c0d162ab86e50f2c714addb7",
    "candidate":"output/three_loop_family_coefficient_reduction/Q10_full/c819164d2dacacef7484941e84222c2d7752ae806a88e5043464de507590da9d/fresh_candidate"},
    "Q02_full":{
    "review_sha256":"b1caa26b7ad2f2738bee3569b33699a917c8f26f1c9b7833b6f3c65862d8b3b8",
    "review_digest":"7418f9503e484b93bcce5b6211e20705d761ea73028779b5b5ef584dcdba3ccf",
    "candidate":"output/three_loop_family_coefficient_reduction/Q02_full/b5c5fdd0a47421527506eda23f59d81f80eba07c40f547c3fe719eddc22f7469/fresh_candidate"}}


def reviewed(root,family,raw,targets,masters,definition,kinematics):
    pin=APPROVED[family];r=json.loads(raw)
    require(inv.sha(raw)==pin["review_sha256"] and core.digest(r)==pin["review_digest"]
            and r["family"]==family and r["status"]=="SAVED_FORM_CLOSURE_GAPS"
            and r["solver_executed"] is False and r["registry_promoted"] is False
            and r["diagrams"]==sorted(targets) and r["gap_candidate"]==pin["candidate"],"unapproved family gap receipt")
    target_union=set().union(*targets.values());cov=r["coverage"]
    missing={inv.tuple12(k) for k in cov["missing_dependencies"]}
    unresolved={inv.tuple12(k) for k in cov["unresolved_targets"]}
    require(cov["target_count"]==len(target_union) and cov["master_count"]==len(masters)
            and cov["closure"] is False and unresolved<=target_union
            and cov["resolved_target_count"]==len(target_union-unresolved)
            and bool(missing) and not missing&masters,"family target scope differs")
    for g,rows in targets.items():
        v=r["individual_coverage"][g]
        require(v["target_count"]==len(rows) and set(map(tuple,v["unresolved_targets"]))<=rows,
                "diagram target scope differs")
    # For this approved review all gaps are actual nonmaster demand; the 13
    # directly resolved targets are masters, not covered by the 79 old rules.
    if family=="Q02_full":
        require(targets["Q02"]==targets["Q45"] and len(target_union)==390
                and len(target_union&masters)==13 and missing==unresolved==target_union-masters,
                "Q02 reviewed gap membership differs")
    if family=="Q10_full":
        require(targets["Q10"]==targets["Q50"] and len(target_union)==154
                and len(target_union&masters)==2 and missing==unresolved==target_union-masters
                and cov["rule_count"]==cov["zero_rule_count"]==0 and not r["source_files"] and not r["exports"],
                "Q10 reviewed gap membership differs")
    if family=="Q07_full":
        require(targets["Q07"]==targets["Q47"] and len(target_union)==400
                and len(target_union&masters)==12 and missing==unresolved==target_union-masters
                and cov["rule_count"]==41 and cov["zero_rule_count"]==0
                and len(r["source_files"])==5
                and [(e["status"],e.get("rule_count")) for e in r["exports"]]==[("ACCEPTED",41),("REJECTED",None)],
                "Q07 reviewed gap membership or historical source disposition differs")
    if family=="Q22_full":
        require(targets["Q22"]==targets["Q25"] and len(target_union)==425
                and len(target_union&masters)==7 and missing==unresolved==target_union-masters
                and cov["rule_count"]==38 and cov["zero_rule_count"]==0
                and len(r["source_files"])==5
                and [(e["status"],e.get("rule_count")) for e in r["exports"]]==[("ACCEPTED",38)],
                "Q22 reviewed gap membership or historical source disposition differs")
    if family=="Q05_full":
        require(targets["Q05"]==targets["Q42"] and len(target_union)==416
                and len(target_union&masters)==14 and missing==unresolved==target_union-masters
                and cov["rule_count"]==101 and cov["zero_rule_count"]==3
                and len(r["source_files"])==5
                and r["individual_coverage"]=={g:cov for g in targets}
                and [(e["status"],e.get("rule_count"),e.get("zero_rule_count")) for e in r["exports"]]
                    ==[("ACCEPTED",101,3),("REJECTED",None,None)],
                "Q05 reviewed gap membership or historical source disposition differs")
    if family=="Q09_full":
        require(targets["Q09"]==targets["Q49"] and len(target_union)==381
                and len(target_union&masters)==12 and missing==unresolved==target_union-masters
                and cov["rule_count"]==21 and cov["zero_rule_count"]==0
                and len(r["source_files"])==5
                and r["individual_coverage"]=={g:cov for g in targets}
                and [(e["status"],e.get("rule_count"),e.get("zero_rule_count")) for e in r["exports"]]
                    ==[("ACCEPTED",21,0)],
                "Q09 reviewed gap membership or historical source disposition differs")
    if family=="Q18_full":
        require(targets["Q18"]==targets["Q38"] and len(target_union)==396
                and len(target_union&masters)==17 and missing==unresolved==target_union-masters
                and cov["rule_count"]==2 and cov["zero_rule_count"]==0
                and len(r["source_files"])==5
                and r["individual_coverage"]=={g:cov for g in targets}
                and [(e["status"],e.get("rule_count"),e.get("zero_rule_count")) for e in r["exports"]]
                    ==[("ACCEPTED",2,0)],
                "Q18 reviewed gap membership or historical source disposition differs")
    files,seed=reuse.gap_files(family,definition,kinematics,masters,missing)
    require(seed==r["gap_seed"] and len(missing|masters)==r["gap_mandatory_count"]
            and [{"path":p,"sha256":inv.sha(b)} for p,b in sorted(files.items())]==r["gap_files"],
            "gap job regenerated bytes differ")
    return r,files,missing


def preflight(root,family):
    pin=APPROVED[family];p=Path("data/three_loop_coefficient_demands")/family/"reuse_review.json"
    raw=inv.read_bytes(root/p);review_host=root/reuse.OUT/family/("review_"+pin["review_digest"]+".json")
    require(inv.read_bytes(review_host)==raw,"actual host review receipt differs")
    _,diagrams,defs,cat,_=inv.load_scope(root);definition=defs["families"][family]
    basis=diagrams[batch.FAMILY_GROUPS[family][0]]
    keys=tuple(inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"])
    idx=inv.read_json(root/pa.REGISTRY);targets={}
    require(idx["catalogue_sha256"]==inv.CATALOGUE_SHA and idx["definitions_sha256"]==inv.DEFINITIONS_SHA,
            "A registry scope mismatch")
    for g in batch.FAMILY_GROUPS[family]:
        e=next(x for x in idx["entries"] if x["diagram"]==g)
        path=pa.REGISTRY.parent/(g+".json");b=inv.read_bytes(root/path)
        require(inv.sha(b)==next(x["sha256"] for x in e["files"] if x["path"]==path.as_posix()),"registered A data changed")
        a=json.loads(b)
        require(a["diagram"]==g and a["basis"]==basis and a["registry_promoted"] is True
                and a["status"]=="REGISTERED_EXACT_PROJECTED_AMPLITUDE","registered A scope mismatch")
        for record in a["sources"]:
            if record["path"].startswith("output/"):
                require(inv.sha(inv.read_bytes(root/record["path"]))==record["sha256"],"registered A source checkpoint changed")
        prep=next(record for record in a["sources"] if record["path"].endswith("/prepare_report.json"))
        signature=inv.read_json(root/prep["path"])["signature"]
        require(batch.context(root,g)[0]==signature,
                "preparation environment changed; do not recompute existing trace")
        targets[g]={inv.tuple12(x["indices"]) for x in a["sections"]["canonical"]["rows"]}
    review,files,missing=reviewed(root,family,raw,targets,set(keys),definition,defs["kinematics_yaml"])
    project=root/review["gap_candidate"]
    require(project.is_dir() and not project.is_symlink(),"approved candidate missing")
    for n,b in files.items():
        p=project/n;require(p.is_file() and not p.is_symlink() and p.read_bytes()==b,"candidate changed: "+n)
    for rec in review["source_files"].values():
        require(inv.sha(inv.read_bytes(root/rec["path"]))==rec["sha256"],"historical FORM source changed")
    return project,files,missing,keys,definition,defs["kinematics_yaml"]


def audit(root,family,project,files,missing,keys,definition,kinematics):
    receipt=inv.read_json(project/guard.RECEIPT)
    require(receipt["success"] is True and receipt["reason"]=="kira_exit" and receipt["kira_returncode"]==0,
            "Kira did not complete; preserve existing project")
    for n,b in files.items():require((project/n).read_bytes()==b,"solver input changed")
    form=project/"results"/family/("kira_"+reuse.TARGET+".inc")
    field=core.ExactField(batch.direct.SYMBOLS,batch.direct.POINTS)
    rules,zeros,sources=reuse.load_export(root,family,definition,kinematics,set(keys),field,project,form)
    coverage=reuse.closure(set(keys),rules,zeros,missing|set(keys))
    report={"status":"FAMILY_GAP_FORM_CLOSURE_PASS" if coverage["closure"] else "FAMILY_GAP_FORM_CLOSURE_GAPS",
            "family":family,"candidate":project.relative_to(root).as_posix(),"coverage":coverage,
            "source_files":sources,"guard_receipt":receipt,"guard_sha256":inv.sha(inv.read_bytes(project/guard.RECEIPT)),
            "registry_promoted":False}
    path=project/("gap_audit_"+core.digest(report)+".json")
    batch.immutable(path,report)
    print("FAMILY_GAP_SOLVE_AUDIT",json.dumps({"path":str(path),**report}),flush=True)
    return coverage["closure"]


def main(root,family,hours=None,check_only=False,solve_only=False):
    project,files,missing,keys,definition,kinematics=preflight(root,family)
    print("FAMILY_GAP_PREFLIGHT_PASS",json.dumps({"family":family,"missing":len(missing),"masters":len(keys),
          "mandatory":len(missing)+len(keys),"candidate":str(project),"check_only":check_only}),flush=True)
    if check_only and not (project/guard.RECEIPT).exists():return 0
    if not (project/guard.RECEIPT).exists():
        require(guard.launch(root,project,hours)==0,"guarded Kira did not finish; preserve state")
    if not audit(root,family,project,files,missing,keys,definition,kinematics):return 2
    if check_only or solve_only:return 0
    # Kira has exited and been audited. Restart the existing native guarded
    # batch; it reuses the exact unchanged scalar checkpoints.
    preflight(root,family)  # Recheck source/environment after a potentially long solver run.
    return subprocess.call([sys.executable,"-u","-m","examples.three_loop_direct_family_batch",
                            "--guard","--family",family],cwd=root)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--family",choices=APPROVED,required=True)
    p.add_argument("--hours",type=int,choices=(2,12,24));p.add_argument("--check-only",action="store_true")
    p.add_argument("--solve-only",action="store_true");a=p.parse_args()
    sys.exit(main(inv.ROOT,a.family,a.hours,a.check_only,a.solve_only))
