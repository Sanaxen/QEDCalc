"""Q08 direct canonical projection + independently audited saved FORM graph.

No trace, coordinate remap, Kira, or Q01 reference reuse. Feed canonical A_i
to common synthesis with identity bridge; preserve original scalar count.
"""
from __future__ import annotations
import json
from pathlib import Path

from examples import three_loop_coefficient_inventory as inv
from examples import three_loop_q08_reduction_review as review
from examples import three_loop_q08_exact_reduction as reduction
from three_loop import exact_master_coefficient_api as core

G,F=review.G,review.F
REDUCTION_SHA="073633ad7b321a1a10300211ce47a199865100f95865ad2c295e232b275ec950"
REDUCTION_DIGEST="902931b95b5e012d32fccc01601bedb56eafd629699877a7d130feb8a2bb4f23"
FORM_SHA="be6111133a57c444d6fcc1252d275f802a1d7967a22f7e18c6767e101e79d6f0"
MASTER_SHA="54fb96753d85b80649a808d6fee6301757c50a79ae1aa47ecb204eb3e0f48c04"
REPORT=reduction.JOB/("reduction_"+REDUCTION_DIGEST+".json")
PIN=Path("data/three_loop_coefficient_demands/Q08/reduction_report.json")
FORM=reduction.JOB/"results"/F/("kira_"+review.TARGET_FILE+".inc")
require=inv.require


def receipt(raw):
    require(inv.sha(raw)==REDUCTION_SHA,"Q08 approved reduction receipt hash mismatch")
    r=json.loads(raw)
    require(core.digest(r)==REDUCTION_DIGEST and r["status"]=="Q08_FORM_TERMINAL_CLOSURE_READY_EXACT_REPLAY_REQUIRED"
            and r["review_sha256"]==reduction.REVIEW_SHA and r["preparation_fingerprint"]==review.FP
            and r["guard"]["success"] is True and r["guard"]["reason"]=="kira_exit" and r["guard"]["kira_returncode"]==0
            and r["form"]==FORM.relative_to(reduction.JOB).as_posix() and r["form_sha256"]==FORM_SHA
            and r["coverage"]=={"target_count":215,"master_count":12,"rule_count":129,"zero_rule_count":74,
                 "master_identity_rules":0,"resolved_target_count":215,"unresolved_targets":[],
                 "missing_dependencies":[],"closure":True,"exact_coefficients_replayed":False}
            and r["master_lists"]==[{"name":n,"count":12,"missing":[],"extra":[],"sha256":MASTER_SHA}
                                     for n in ("masters","masters.final")]
            and r["exact_coefficient_synthesis_performed"] is False and r["registry_promoted"] is False,
            "Q08 reduction receipt scope mismatch")
    return r


def direct_rows(canonical,field,expected):
    rows={}
    for row in canonical["rows"]:
        key=inv.tuple12(row["indices"])
        v=field.decode(row["rational"])
        require(key not in rows and bool(v),"duplicate or zero canonical coefficient")
        rows[key]=[(v.as_expr(),1)]
    require(set(rows)==set(expected) and len(rows)==207,"Q08 canonical demand mismatch")
    return rows


def checked_inputs(root):
    raw=inv.read_bytes(root/REPORT)
    require(raw==inv.read_bytes(root/PIN),"approved reduction receipt differs from host")
    rec=receipt(raw)
    project,targets,masters,files=reduction.preflight(root)
    require(inv.sha(inv.read_bytes(root/FORM))==FORM_SHA,"Q08 FORM bytes changed")
    require(reduction.audit(project,targets,masters)==rec,"current reduction closure or receipt differs")
    prep,canonical,actual_keys,actual_masters,_,_=review.approved(root,
        inv.read_bytes(root/review.PREP/"prepare_report.json"),inv.read_bytes(root/review.PREP/"canonical_projection.json"))
    require(actual_keys==targets and actual_masters==masters,"approved demand changed")
    for path,sha in prep["signature"]["code"].items():
        require(inv.sha((root/path).read_bytes())==sha,"prepared source code changed: "+path)
    return prep,canonical,targets,masters,files,rec


def preflight(root,regression):
    paths=[REPORT,PIN,FORM,review.PREP/"prepare_report.json",review.PREP/"canonical_projection.json",
           review.PREP/"scalar_projection.json",review.PREP/"canonical_targets.txt",
           reduction.REVIEW,reduction.PIN,reduction.JOB/reduction.RECEIPT,
           FORM.parent/"masters",FORM.parent/"masters.final"]
    missing=[p.as_posix() for p in paths if not (root/p).is_file()]
    if missing:
        return {"status":"BLOCKED_MISSING_INPUT","missing":missing}
    try:
        receipt(inv.read_bytes(root/REPORT))
        require(inv.sha(inv.read_bytes(root/FORM))==FORM_SHA,"Q08 FORM bytes changed")
    except (OSError,ValueError,KeyError,TypeError) as exc:
        return {"status":"BLOCKED_INPUT_RECEIPT_INVALID","detail":str(exc)}
    return {"status":"READY_PREFLIGHT_ONLY","preparation_fingerprint":review.FP,"canonical_targets":207}


def build(root,regression):
    from three_loop.master_coefficient_api import load_reduction_graph
    prep,canonical,targets,masters,files,rec=checked_inputs(root)
    _,diagrams,_,catalogue,_=inv.load_scope(root)
    basis=diagrams[G]
    keys=tuple(inv.parse_key(x,F) for x in next(c for c in catalogue["families"] if c["family"]==F)["masters"])
    require(set(keys)==masters and len(keys)==12 and basis==prep["signature"]["basis"],"Q08 registry mismatch")
    sig=prep["signature"];field=core.ExactField(sig["symbols"],sig["points"])
    raw=direct_rows(canonical,field,targets)
    m,rules,zeros=load_reduction_graph(root/FORM,root/FORM.parent/"masters.final",F)
    require(m==masters and len(rules)==129 and len(zeros)==74
            and set(rules)|set(zeros)==targets-masters,"Q08 reduction graph scope differs")
    paths=[REPORT,PIN,FORM,FORM.parent/"masters",FORM.parent/"masters.final",
           review.PREP/"prepare_report.json",review.PREP/"canonical_projection.json",review.PREP/"scalar_projection.json",
           review.PREP/"canonical_targets.txt",reduction.REVIEW,reduction.PIN,reduction.JOB/reduction.RECEIPT]
    paths.extend(reduction.JOB/p for p in files)
    source_files={p.as_posix():inv.pinned_record(root,root/p) for p in paths}
    code={p:inv.sha((root/p).read_bytes()) for p in (
        "examples/three_loop_q08_coefficient_adapter.py","examples/three_loop_exact_coefficients.py",
        "examples/three_loop_q08_exact_reduction.py","examples/three_loop_q08_reduction_review.py",
        "three_loop/master_coefficient_api.py","three_loop/kira_form_parser.py")}
    job=core.CoefficientJob(G,F,basis["basis_id"],keys,tuple(sig["symbols"]),tuple(tuple(x) for x in sig["points"]),
        207,frozenset(targets),raw,rules,frozenset(zeros),
        {"basis":basis,"preparation_fingerprint":review.FP,"preparation_report_sha256":review.REPORT_SHA,
         "canonical_projection_sha256":review.CANONICAL_SHA,"reduction_report_sha256":REDUCTION_SHA,
         "reduction_review_sha256":reduction.REVIEW_SHA,"form_sha256":FORM_SHA,"source_files":source_files,
         "current_orchestration_code":code,"formal_input":sig["formal_input"],
         "direct_canonical_projection":True,"source_scalar_term_count":192,
         "native_count_semantics":"207 saved canonical coefficient rows; identity bridge",
         "physical_normalization_reconciled":False,"preparation_signature":sig})
    return job,None


def verify(root,job):
    checked_inputs(root)
    for rec in job.bindings["source_files"].values():
        require(inv.sha(inv.read_bytes(root/rec["path"]))==rec["sha256"],"Q08 source changed during synthesis")
    for p,h in job.bindings["current_orchestration_code"].items():
        require(inv.sha((root/p).read_bytes())==h,"Q08 synthesis adapter changed")
    print("COMMON_Q08_PREPARED_AND_REDUCED_SOURCES_UNCHANGED",flush=True)
