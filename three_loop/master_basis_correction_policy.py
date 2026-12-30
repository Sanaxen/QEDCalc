"""Evidence-bound operational correction of nine registered master bases.

The historical ready reports remain immutable. This policy binds the corrected
IDs to the actual-host collective preflight and committed full catalogue.
"""
from pathlib import Path
import hashlib
import json
import re
from three_loop.vp05_registration_policy import require,sha,read,scoped

MODE="operational-raw-master-correction-v1"
ROOT=Path(__file__).resolve().parents[1]
CATALOG_REL=Path("data/three_loop_master_basis_catalog.json")
CATALOG_SHA="00f78b6a9dda66c01e3299d246a8b0bff8d069a110242e8f2a561ed96cd82a99"
PREFLIGHT_REL=Path("output/three_loop_integral_family_audit/three_loop_stage5_master_correction_preflight_1798624006694907700.json")
PREFLIGHT_SHA="53158843cd78dc8c7c4a6aeb60d2d5dcc1558d850b4b534fe84dd89176c745d2"
CORRECTIONS={'Q02_full': {'old_basis_id': 'Q02_final17', 'proposed_basis_id': 'Q02_final31', 'old_count': 17, 'new_count': 31, 'master_source': 'output/kira_q02_full_firefly_final17_r10s4d2/results/Q02_full/masters', 'master_sha256': '6eccc0976e7e473582a6fdc234ecbf5e4f2d9b61513abfa9e5c3660d03e65739', 'report': 'three_loop_stage5_legacy_full_master_q02_1798608862288418000.json', 'report_sha256': 'd5a355a2c5de04a1832177420470797349f7b413d62cb3c38f99511ba9b759fa', 'original_targets': 110, 'verified_nonmasters': 79}, 'Q05_full': {'old_basis_id': 'Q05_final13', 'proposed_basis_id': 'Q05_final31', 'old_count': 13, 'new_count': 31, 'master_source': 'output/kira_q05_full_stage5_full_master_candidate_expanded_r8s3d3/results/Q05_full/masters', 'master_sha256': 'a1c2bd6382ef4de18da17326695d32d5d3dd142e3eafbd265a145b1fb5863197', 'report': 'three_loop_stage5_legacy_full_master_q05_composite_1798614256932231900.json', 'report_sha256': '632eff478b93a87846c213874b838dd68dabb686f917dfa6fc3b749aa3d2ce6f', 'original_targets': 78, 'verified_nonmasters': 104}, 'Q07_full': {'old_basis_id': 'Q07_final25', 'proposed_basis_id': 'Q07_final30', 'old_count': 25, 'new_count': 30, 'master_source': 'output/kira_q07_full_stage5_full_master_candidate_firefly_r8s4d2/results/Q07_full/masters', 'master_sha256': '73daa31c8fa0f18c4d040b62546fd4df84fcc744502c292134f8e61218df38b0', 'report': 'three_loop_stage5_legacy_full_master_q07_firefly_1798615840091952100.json', 'report_sha256': '663a48d6d976dd587e3a1cf39f16632a23372776ff674dd7cd9e9b1628d865ec', 'original_targets': 71, 'verified_nonmasters': 41}, 'Q09_full': {'old_basis_id': 'Q09_final17', 'proposed_basis_id': 'Q09_final32', 'old_count': 17, 'new_count': 32, 'master_source': 'output/kira_q09_full_stage5_full_master_candidate_firefly_r8s3d2/results/Q09_full/masters', 'master_sha256': 'ec17df2b97cc4a32d875f22b28c1679a67f6655acd18ce7ef8382f58a2b1e9ed', 'report': 'three_loop_stage5_legacy_full_master_q09_firefly_1798617318604224400.json', 'report_sha256': '9597b0c8459ac77b2650b3d24eb0306d84905dd7f84b7d9122ce3f99120687a7', 'original_targets': 53, 'verified_nonmasters': 21}, 'Q12_full': {'old_basis_id': 'Q12_final24', 'proposed_basis_id': 'Q12_final63', 'old_count': 24, 'new_count': 63, 'master_source': 'output/kira_q12_full_stage5_full_master_candidate_firefly_r8s3d2/results/Q12_full/masters', 'master_sha256': '04db522ab904a2fa2036091a9de88648bac5a872ce252f1b05f1c08adbcd18d7', 'report': 'three_loop_stage5_legacy_full_master_q12_firefly_1798622606616487700.json', 'report_sha256': '02d406c445ed2b33f9181f414246ee9087d6917d25b5093edf108feb74701d19', 'original_targets': 85, 'verified_nonmasters': 22}, 'Q17_full': {'old_basis_id': 'Q17_final23', 'proposed_basis_id': 'Q17_final61', 'old_count': 23, 'new_count': 61, 'master_source': 'output/kira_q17_full_stage5_full_master_candidate_firefly_r8s3d2/results/Q17_full/masters', 'master_sha256': 'd3a23514f31ad25a9f790d3442ed9e978a0130ec7cf590be5f7720c2bcc1a275', 'report': 'three_loop_stage5_legacy_full_master_q17_firefly_1798622731531917400.json', 'report_sha256': '8eddbce0d3c2ea649910c0dd8f4eeb3349ae440cbc4b98aca8e77b4b78635f2c', 'original_targets': 90, 'verified_nonmasters': 29}, 'Q18_full': {'old_basis_id': 'Q18_final3', 'proposed_basis_id': 'Q18_final36', 'old_count': 3, 'new_count': 36, 'master_source': 'output/kira_q18_full_stage5_full_master_candidate_firefly_r8s3d1/results/Q18_full/masters', 'master_sha256': 'cd1c1cb1c2e142f269ecd0ad0687ee1c1a5e85d9062c74137538bec3e4514275', 'report': 'three_loop_stage5_legacy_full_master_q18_firefly_1798622558989581300.json', 'report_sha256': '4486350ee3e9ade98028a694aac9911f55d680667d3afdd1271971290973760c', 'original_targets': 38, 'verified_nonmasters': 2}, 'Q20_full': {'old_basis_id': 'Q20_final1', 'proposed_basis_id': 'Q20_final38', 'old_count': 1, 'new_count': 38, 'master_source': 'output/kira_q20_full_stage5_full_master_candidate_firefly_r8s3d1/results/Q20_full/masters', 'master_sha256': '2b492240c94ea452b27ed9c6e6b036c8b9e5b92e4c06017b5f27a769a5c78df3', 'report': 'three_loop_stage5_legacy_full_master_q20_firefly_1798622506381700000.json', 'report_sha256': 'db021f51fad5005d1e4960c2375b09e8a2a72dd1c9e742f8319b79380071a535', 'original_targets': 39, 'verified_nonmasters': 1}, 'Q22_full': {'old_basis_id': 'Q22_final14', 'proposed_basis_id': 'Q22_final30', 'old_count': 14, 'new_count': 30, 'master_source': 'output/kira_q22_full_stage5_full_master_candidate_firefly_r8s3d2/results/Q22_full/masters', 'master_sha256': '7246b211d7590ce4f685d08837e62bd261e6189e39272e27f713579b3293b418', 'report': 'three_loop_stage5_legacy_full_master_q22_firefly_1798622861737059800.json', 'report_sha256': '1463860a9c22ac1239f4d4dba03279ae0c89485e8119978a6008e9af15854fd6', 'original_targets': 68, 'verified_nonmasters': 38}}

CORRECTED_IDS={f:r["proposed_basis_id"] for f,r in CORRECTIONS.items()}
LIMITATIONS={"global_independence_proven":False,"independent_ibp_replay":False,
             "arbitrary_seed_closure_proven":False}

def metadata(family):
    r=CORRECTIONS[family]
    return {"proof_mode":MODE,"supersedes_basis_id":r["old_basis_id"],
            "preflight_sha256":PREFLIGHT_SHA,"catalogue_sha256":CATALOG_SHA,
            "master_source":r["master_source"],"master_source_sha256":r["master_sha256"],
            "evidence_report_sha256":r["report_sha256"],
            "original_targets":r["original_targets"],"verified_nonmasters":r["verified_nonmasters"],
            **LIMITATIONS}

def normalized_hash(values):
    return hashlib.sha256(("\n".join(sorted(values))+"\n").encode()).hexdigest()

def validate_catalogue(data):
    require(data["schema_version"]==1 and data["status"]=="SOURCE_REGISTERED_OPERATIONAL_MASTER_BASIS"
            and data["preflight_sha256"]==PREFLIGHT_SHA and data["global_independence_proven"] is False
            and data["family_count"]==45 and data["diagram_count"]==72
            and data["family_summed_master_count"]==3849,"Catalogue identity")
    rows=data["families"]
    require(len(rows)==len({r["family"] for r in rows})==45,"Catalogue family scope")
    diagrams=[d for r in rows for d in r["diagram_ids"]]
    require(len(diagrams)==len(set(diagrams))==72,"Catalogue diagram scope")
    require(sum(r["master_count"] for r in rows)==3849,"Catalogue master total")
    for r in rows:
        f=r["family"];masters=r["masters"];n=r["master_count"]
        require(r["basis_id"]==f.removesuffix("_full")+"_final"+str(n)
                and n==len(masters)==len(set(masters)) and masters==sorted(masters)
                and r["normalized_set_sha256"]==normalized_hash(masters)
                and all(re.fullmatch(re.escape(f)+r"\[-?\d+(,-?\d+){11}\]",k) for k in masters),
                "Catalogue master identities: "+f)
        if f in CORRECTIONS:
            c=CORRECTIONS[f]
            require(r["basis_id"]==c["proposed_basis_id"] and r["master_source"]==c["master_source"],
                    "Catalogue correction mismatch: "+f)
    require(set(CORRECTIONS)<={r["family"] for r in rows},"Missing corrections")
    return {r["family"]:r for r in rows}

def load_catalogue(root=ROOT):
    p=Path(root)/CATALOG_REL
    require(sha(p)==CATALOG_SHA,"Committed master catalogue hash")
    return validate_catalogue(read(p))

def preflight(root):
    p=scoped(root,PREFLIGHT_REL)
    require(sha(p)==PREFLIGHT_SHA,"Collective preflight hash")
    a=read(p)
    require(a["status"]=="MASTER_CORRECTION_PREFLIGHT_VERIFIED_NOT_REGISTERED"
            and a["registry_mutated"] is False and a["solver_executed"] is False
            and a["global_independence_proven"] is False and a["independent_ibp_replay"] is False
            and a["registered_families"]==45 and a["registered_diagrams"]==72
            and a["proposed_master_count_family_sum"]==3849 and len(a["evidence_sha256"])==732
            and set(a["corrected"])==set(CORRECTIONS),"Collective preflight identity")
    return a

def verify_family(root,family,ready=None):
    from three_loop.master_basis_api import parse_masters_final
    root=Path(root).resolve();a=preflight(root);cat=load_catalogue(root)[family]
    r=CORRECTIONS[family];actual=a["corrected"][family]
    require(all(actual[k]==v for k,v in r.items()) and actual["masters"]==cat["masters"],
            "Correction preflight row mismatch")
    report=scoped(root,PREFLIGHT_REL.parent/r["report"])
    source=scoped(root,r["master_source"])
    require(sha(report)==r["report_sha256"] and sha(source)==r["master_sha256"]
            and set(parse_masters_final(source,family))==set(cat["masters"]),"Actual corrected source changed")
    evidence=[{"path":str(root/PREFLIGHT_REL),"sha256":PREFLIGHT_SHA},
              {"path":str(report),"sha256":r["report_sha256"]},
              {"path":str(source),"sha256":r["master_sha256"]}]
    if ready is not None and Path(ready).is_file():
        path=scoped(root,ready);h=sha(path)
        require(a["evidence_sha256"].get(path.relative_to(root).as_posix())==h,"Historical ready changed")
        evidence.append({"path":str(path),"sha256":h})
    return {"basis_id":r["proposed_basis_id"],"master_count":r["new_count"],**metadata(family),
            "evidence":evidence}

def verify_all(root,registry):
    from three_loop.master_basis_api import parse_masters_final
    root=Path(root).resolve();a=preflight(root);catalogue=load_catalogue(root)
    require(set(catalogue)==set(registry),"Registry catalogue scope")
    require({r["family"]:r for r in a["families"]}==catalogue,"Catalogue differs from actual preflight")
    for path,h in a["evidence_sha256"].items():
        require(sha(scoped(root,path))==h,"Preflight evidence changed: "+path)
    for f,r in catalogue.items():
        entry=registry[f]
        require(entry["master_basis_id"]==r["basis_id"]
                and sorted(entry["confirmed_diagrams"])==r["diagram_ids"],"Registry mismatch: "+f)
        if f in CORRECTIONS:
            require(entry["master_basis_certification"]==metadata(f),"Correction metadata mismatch")
            verify_family(root,f)
        source=r["master_source"]
        if f in ("Q08_full","Q10_full"):
            p=scoped(root,PREFLIGHT_REL.parent/source)
            legacy=read(p)
            masters=next(x["baseline_masters"] for x in legacy["families"] if x["family"]==f)
        else:
            p=scoped(root,source)
            masters=parse_masters_final(p,f)
        require(sorted(set(masters))==r["masters"],"Actual catalogue source mismatch: "+f)
        require(a["evidence_sha256"].get(p.relative_to(root).as_posix())==sha(p),"Unpinned basis source: "+f)
    return catalogue
