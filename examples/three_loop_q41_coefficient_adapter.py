"""Consume the verified Q41 host preparation without recomputing its trace.

The approved preparation receipt and native sparse checkpoint are pinned by
byte SHA256, not regenerated under a newer code fingerprint. The only reused
Q01 quantities are registered master coordinates and saved IBP reductions.
"""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path

from examples import three_loop_coefficient_inventory as inv
from three_loop import exact_master_coefficient_api as core

G="Q41"
F="Q01_full"
FP="39bdd33c2a66cdf1ac04ec85562f4a01d98cbd465a9a3ae3119f453303ea7a76"
PREP_DIR=Path("output/three_loop_coefficient_prepare")/G/FP
REPORT=PREP_DIR/"prepare_report.json"
NATIVE=PREP_DIR/"native_projection.json"
REPORT_SHA="2d590280bf52518036b187797abd5c5d6704de1f80de2ba35c084d707e2120a0"
NATIVE_SHA="ec7235def3743f13abac5722fc8dbbb8c1e7ecaf78a1a4f61f2383e393eab745"
# These two orchestration modules change in the next release. Their historical
# hashes remain in the pinned receipt. All other recorded source bytes must match.
WRAPPERS={"examples/three_loop_exact_coefficients.py",
          "examples/three_loop_q41_coefficient_prepare.py"}
require=inv.require


def receipt(raw):
    require(inv.sha(raw)==REPORT_SHA,"Q41 approved preparation report hash mismatch")
    obj=json.loads(raw)
    sig=obj["signature"]
    require(obj["fingerprint"]==FP==core.digest(sig) and sig["diagram"]==obj["diagram"]==G
            and obj["family"]==F and obj["basis_id"]==sig["basis"]["basis_id"]=="Q01_final60"
            and obj["status"]=="Q41_DEMAND_COVERED_NOT_COEFFICIENT_PROOF"
            and obj["native_sha256"]==NATIVE_SHA and obj["native_count"]==910
            and obj["canonical_target_count"]==944 and obj["expanded_bridge_terms"]==2566
            and obj["coefficient_synthesis_performed"] is False and obj["registry_promoted"] is False
            and obj["physical_normalization_reconciled"] is False,"Q41 preparation scope mismatch")
    targets=[inv.tuple12(k) for k in obj["canonical_targets"]]
    require(targets==sorted(set(targets)) and len(targets)==944,"invalid approved targets")
    c=obj["form_coverage"]
    require(c["closure"] is True and c["target_count"]==c["resolved_target_count"]==944
            and c["master_count"]==60 and c["rule_count"]==874 and c["zero_rule_count"]==37
            and not c["unresolved_targets"] and not c["missing_dependencies"]
            and c["exact_coefficients_replayed"] is False,"Q41 preparation coverage mismatch")
    return obj


def decode_native(raw,expected_sha,fp,field,expected_count):
    require(inv.sha(raw)==expected_sha,"Q41 native checkpoint byte hash mismatch")
    obj=json.loads(raw)
    rows=obj["rows"]
    require(obj["diagram"]==G and obj["fingerprint"]==fp
            and obj["source_scope"]=="Q41 own projected scalar numerator"
            and obj["rows_sha256"]==core.digest(rows) and len(rows)==expected_count,
            "Q41 native checkpoint binding mismatch")
    keys=[inv.tuple12(row["indices"]) for row in rows]
    require(keys==sorted(set(keys)) and bool(keys),"invalid native index ordering")
    values=[]
    for key,row in zip(keys,rows):
        value=field.decode(row["rational"])
        require(bool(value),"zero native coefficient")
        values.append((key,value.as_expr()))
    return values


def preflight(root,regression):
    from examples import three_loop_q01_coefficient_archive as old
    missing=[str(p) for p in (REPORT,NATIVE,Path(old.RECEIPT)) if not (root/p).is_file()]
    if missing:
        return {"status":"BLOCKED_MISSING_INPUT","missing":missing}
    try:
        obj=receipt(inv.read_bytes(root/REPORT))
        require(inv.sha(inv.read_bytes(root/NATIVE))==NATIVE_SHA,"native checkpoint hash mismatch")
        missing=[f["path"] for f in obj["signature"]["source_files"].values() if not (root/f["path"]).is_file()]
        if missing:
            return {"status":"BLOCKED_MISSING_INPUT","missing":missing}
    except (OSError,ValueError,KeyError,TypeError) as exc:
        return {"status":"BLOCKED_INPUT_RECEIPT_INVALID","detail":str(exc)}
    return {"status":"READY_PREFLIGHT_ONLY","preparation_fingerprint":FP,"canonical_targets":944}


def verify_sources(root,sig):
    from examples import three_loop_exact_coefficients as batch
    require(inv.sha(batch.archive_bytes(root))==batch.Q01_ARCHIVE_SHA,"Q01 reference changed")
    require(inv.sha(inv.read_bytes(root/REPORT))==REPORT_SHA
            and inv.sha(inv.read_bytes(root/NATIVE))==NATIVE_SHA,"Q41 prepared inputs changed")
    require(inv.sha(inv.read_bytes(root/inv.TOPOLOGIES))==sig["topologies_sha256"],"topology changed")
    for f in sig["source_files"].values():
        require(inv.sha(inv.read_bytes(root/f["path"]))==f["sha256"],"saved source changed: "+f["path"])
    for path,sha in sig["code"].items():
        if path not in WRAPPERS:
            require(inv.sha((root/path).read_bytes())==sha,"prepared source code changed: "+path)
    formal=next(x for x in inv.load_scope(root)[4]["files"] if x["diagram_id"]==G)
    topology=next(x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"] if x["id"]==G)
    require(inv.check_input(root,formal,topology)==sig["formal_input"],"Q41 formal input changed")


def build(root,regression):
    from examples import three_loop_exact_coefficients as batch
    from examples import three_loop_q01_coefficient_archive as old
    from three_loop.kira_isp_bridge import expand_qedcalc_integral_to_kira
    from three_loop.master_coefficient_api import load_reduction_graph
    from three_loop.canonical_family_bootstrap import q01_reuse_witness
    obj=receipt(inv.read_bytes(root/REPORT));sig=obj["signature"]
    families,diagrams,definitions,catalogue,_=inv.load_scope(root)
    basis=families[F]
    keys=tuple(inv.parse_key(x,F) for x in next(c for c in catalogue["families"] if c["family"]==F)["masters"])
    require(diagrams[G]==basis==sig["basis"] and len(keys)==60,"registered Q41 basis mismatch")
    registered=batch.reference_q01(root,basis,keys,batch.registry(root))
    refsig=registered["replay"]["signature"]
    files=old.verify_current_inputs(root,catalogue,definitions)["files"]
    require(files==sig["source_files"]==refsig["source_files"]
            and sig["registered_q01_sha256"]==batch.Q01_ARCHIVE_SHA
            and sig["symbols"]==refsig["symbols"] and sig["points"]==refsig["points"],
            "Q41 reduction/field provenance mismatch")
    verify_sources(root,sig)
    topo={x["id"]:x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"]}
    require(q01_reuse_witness(topo[G],topo["Q01"])==sig["witness"],"Q41 denominator witness changed")
    field=core.ExactField(sig["symbols"],sig["points"])
    projected=decode_native(inv.read_bytes(root/NATIVE),NATIVE_SHA,FP,field,910)
    print("COMMON_Q41_PREPARED_NATIVE_LOADED",len(projected),flush=True)
    raw=defaultdict(list)
    for key,coeff in projected:
        for term in expand_qedcalc_integral_to_kira(key).terms:
            raw[term.kira_indices].append((coeff,term.coefficient))
    expected=frozenset(inv.tuple12(k) for k in obj["canonical_targets"])
    require(set(raw)==expected and sum(map(len,raw.values()))==2566,"Q41 actual bridge scope differs")
    require(inv.audit_form_graph(root/files["form"]["path"],F,set(keys),expected)==obj["form_coverage"],
            "Q41 actual FORM coverage differs")
    masters,rules,zeros=load_reduction_graph(root/files["form"]["path"],root/files["masters_final"]["path"],F)
    require(masters==set(keys) and len(rules)==874 and len(zeros)==37,"Q41 reduction graph differs")
    code={p:inv.sha((root/p).read_bytes()) for p in sorted(WRAPPERS|{Path(__file__).relative_to(root).as_posix()})}
    job=core.CoefficientJob(G,F,basis["basis_id"],keys,tuple(sig["symbols"]),tuple(tuple(x) for x in sig["points"]),
            len(projected),expected,dict(raw),rules,frozenset(zeros),
            {"basis":basis,"preparation_fingerprint":FP,"preparation_report_sha256":REPORT_SHA,
             "native_projection_sha256":NATIVE_SHA,"preparation_signature":sig,
             "current_orchestration_code":code,"source_files":files,
             "registered_archive_sha256":batch.Q01_ARCHIVE_SHA,"formal_input":sig["formal_input"]})
    # Q01 is NOT a reference coefficient vector for this diagram.
    return job,None


def verify(root,job):
    verify_sources(root,job.bindings["preparation_signature"])
    for path,sha in job.bindings["current_orchestration_code"].items():
        require(inv.sha((root/path).read_bytes())==sha,"adapter changed during calculation")
    print("COMMON_Q41_PREPARED_AND_REGISTERED_SOURCES_UNCHANGED",flush=True)
