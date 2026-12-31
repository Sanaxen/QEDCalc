"""Common three-loop coefficient batch: explicit adapters, ready-only plan.

The first adapter performs Q01 regression against the registered exact archive.
Other diagrams remain blocked until a diagram-specific preparation adapter and
verified reduction coverage are available. Never launches Kira or a trace.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import sys

from examples import three_loop_coefficient_inventory as inv
from three_loop import exact_master_coefficient_api as core

ROOT=inv.ROOT
REGISTRY=Path("data/three_loop_master_coefficients/index.json")
Q01_ARCHIVE=Path("data/three_loop_master_coefficients/Q01.json")
Q01_ARCHIVE_SHA="d71768b424f7c76bc798c1e10ccec44bf97203e32ff33c8031b4160a4bff1a0b"
@dataclass(frozen=True)
class DiagramAdapter:
    preflight: object
    build: object
    verify: object

ADAPTERS={}
require=inv.require


def registry(root):
    j=inv.read_json(root/REGISTRY)
    require(j["catalogue_sha256"]==inv.CATALOGUE_SHA and j["definitions_sha256"]==inv.DEFINITIONS_SHA
            and j["diagram_count"]==72 and j["coefficient_slots"]==5999,"registry scope mismatch")
    entries={e["diagram"]:e for e in j["entries"]}
    require(len(entries)==len(j["entries"])==j["registered_diagrams"]
            and sum(e["coefficient_slots"] for e in entries.values())==j["registered_slots"],
            "registry totals mismatch")
    return entries


def archive_bytes(root):
    # Git may have checked out the already-registered JSON with CRLF before
    # the archive eol rule was introduced. Hash the canonical Git LF bytes.
    return inv.read_bytes(root/Q01_ARCHIVE).replace(b"\r\n",b"\n")


def reference_q01(root, basis, keys, entries):
    entry=entries["Q01"]
    require(entry["family"]=="Q01_full" and entry["basis_id"]==basis["basis_id"]
            and entry["coefficient_slots"]==60 and entry["nonzero"]==60
            and entry["physical_normalization_reconciled"] is False
            and entry["status"]=="REGISTERED_EXACT_PROJECTED_SCALAR_COEFFICIENTS",
            "registered Q01 metadata mismatch")
    file=next(x for x in entry["files"] if x["path"]==Q01_ARCHIVE.as_posix())
    data=archive_bytes(root)
    require(inv.sha(data)==file["sha256"]==Q01_ARCHIVE_SHA,"registered Q01 data mismatch")
    a=json.loads(data)
    require(a["status"]==entry["status"] and a["basis"]==basis and a["diagram_id"]=="Q01"
            and a["coefficient_count"]==60 and a["nonzero_count"]==60
            and a["scope"]["physical_normalization_reconciled"] is False
            and a["scope"]["overall_physical_prefactor"] is None,"registered Q01 scope mismatch")
    r=a["replay"];audit=a["independent_exact_audit"]
    require(audit["status"]=="Q01_INDEPENDENT_EXACT_COEFFICIENT_AUDIT_PASS"
            and audit["exact_matches"]==60 and len(audit["rows"])==60
            and core.digest(audit["signature"])==audit["fingerprint"]
            and core.digest(r["signature"])==r["fingerprint"]
            and audit["signature"]["replay_fingerprint"]==r["fingerprint"]
            and audit["signature"]["basis"]==basis,"registered Q01 receipt mismatch")
    for obj,name in ((r,"fresh_replay"),(audit,"independent_exact_audit")):
        raw=(json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n").encode()
        require(inv.sha(raw)==a["receipt_sha256"][name],"embedded receipt byte mismatch")
    rows=r["coefficients"]
    require(len(rows)==len(keys)==60,"registered Q01 row count mismatch")
    for i,(row,proof,key) in enumerate(zip(rows,audit["rows"],keys),1):
        require(row["master_number"]==proof["master_number"]==i
                and tuple(row["indices"])==tuple(proof["indices"])==key
                and proof["claim_sha256"]==core.digest(row["rational"])
                and proof["exact_equal"] is True,"registered Q01 row audit mismatch")
    return a


def plan(root,diagram=None,regression=False):
    families,diagrams,_,_,_=inv.load_scope(root)
    entries=registry(root)
    require(set(entries)<=set(diagrams),"unknown registered diagram")
    rows=[]
    for g in inv.EXPECTED_IDS:
        if diagram is not None and g!=diagram:
            continue
        basis=diagrams[g]
        entry=entries.get(g)
        if entry is not None:
            require(entry["family"]==basis["family"] and entry["basis_id"]==basis["basis_id"]
                    and entry["coefficient_slots"]==basis["master_count"],"registry basis mismatch")
        if entry and not regression:
            status="ALREADY_REGISTERED"
        elif g not in ADAPTERS:
            status="BLOCKED_DIAGRAM_ADAPTER_NOT_IMPLEMENTED"
        else:
            adapter_result=ADAPTERS[g].preflight(root,regression)
            status=adapter_result["status"]
        row={"diagram":g,"family":basis["family"],"slots":basis["master_count"],"status":status}
        if g in ADAPTERS and not (entry and not regression):
            row.update(adapter_result)
        rows.append(row)
    require(diagram is None or len(rows)==1,"unknown diagram")
    return rows


def preflight_q01(root, regression):
    from examples import three_loop_q01_coefficient_archive as old
    if not regression:
        return {"status":"BLOCKED_REGRESSION_REQUIRED"}
    receipt=root/old.RECEIPT
    missing=[]
    if not receipt.is_file():
        missing.append(old.RECEIPT)
    else:
        try:
            b=inv.read_bytes(receipt)
            require(inv.sha(b)==old.RECEIPT_SHA,"reference inventory receipt changed")
            ref=old.check_recorded_closure(json.loads(b))
            missing.extend(f["path"] for f in ref["files"].values() if not (root/f["path"]).is_file())
        except (OSError,ValueError,KeyError,TypeError) as exc:
            return {"status":"BLOCKED_INPUT_RECEIPT_INVALID","detail":str(exc)}
    if missing:
        return {"status":"BLOCKED_MISSING_INPUT","missing":missing}
    return {"status":"READY_REGRESSION_PREFLIGHT_ONLY"}


def build_q01(root, regression):
    """Validated adapter for the original saved Q01 projection and FORM table."""
    require(regression,"Q01 already registered; explicit regression required")
    from examples import three_loop_q01_coefficient_archive as old
    from examples import three_loop_q01_projected_amplitude_master_coefficients as q01
    from three_loop.kira_isp_bridge import expand_qedcalc_integral_to_kira
    from three_loop.master_coefficient_api import load_reduction_graph
    families,_,definitions,catalogue,manifest=inv.load_scope(root)
    b=families["Q01_full"]
    c=next(c for c in catalogue["families"] if c["family"]=="Q01_full")
    keys=tuple(inv.parse_key(x,"Q01_full") for x in c["masters"])
    registered=reference_q01(root,b,keys,registry(root))
    checked=old.verify_current_inputs(root,catalogue,definitions)
    files=checked["files"]
    signature=registered["replay"]["signature"]
    require(files==signature["source_files"],"registered source artifact set changed")
    formal=next(x for x in manifest["files"] if x["diagram_id"]=="Q01")
    topology=next(x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"] if x["id"]=="Q01")
    input_rec=inv.check_input(root,formal,topology)
    require(input_rec==signature["formal_input"],"formal input mismatch")
    # The regression deliberately binds the validated source parser/bridge code.
    for path,sha in signature["code"].items():
        require(inv.sha((root/path).read_bytes())==sha,"registered replay source code changed: "+path)
    require(q01.SOURCE==root/files["native"]["path"],"native source mismatch")
    print("COMMON_Q01_LOADING_NATIVE",flush=True)
    projected=q01._load_projected_terms()
    raw=defaultdict(list)
    for key,coeff,_ in projected:
        for term in expand_qedcalc_integral_to_kira(key).terms:
            raw[term.kira_indices].append((coeff,term.coefficient))
    expected=q01._load_family_file(root/files["targets944"]["path"],944)
    require(len(projected)==910 and set(raw)==expected and sum(map(len,raw.values()))==2566,
            "Q01 bridge scope mismatch")
    print("COMMON_Q01_LOADING_FORM",flush=True)
    masters,rules,zeros=load_reduction_graph(root/files["form"]["path"],
                       root/files["masters_final"]["path"],"Q01_full")
    require(masters==set(keys) and len(rules)==874 and len(zeros)==37,"Q01 reduction scope mismatch")
    job=core.CoefficientJob("Q01","Q01_full",b["basis_id"],keys,
         tuple(signature["symbols"]),tuple(tuple(x) for x in signature["points"]),len(projected),
         frozenset(expected),dict(raw),rules,frozenset(zeros),
         {"registered_archive_sha256":Q01_ARCHIVE_SHA,"source_files":files,
          "formal_input":input_rec,"basis":b,"original_code":signature["code"],
          "adapter_sha256":inv.sha(Path(__file__).read_bytes())})
    return job,registered["replay"]["coefficients"]


def verify_q01(root,job):
    for f in job.bindings["source_files"].values():
        require(inv.sha(inv.read_bytes(root/f["path"]))==f["sha256"],"source changed during execution")
    require(inv.sha(archive_bytes(root))==Q01_ARCHIVE_SHA,"registered reference changed")
    print("COMMON_Q01_REGISTERED_REFERENCE_UNCHANGED",flush=True)


ADAPTERS["Q01"]=DiagramAdapter(preflight_q01,build_q01,verify_q01)
from examples import three_loop_q41_coefficient_adapter as q41
ADAPTERS["Q41"]=DiagramAdapter(q41.preflight,q41.build,q41.verify)
from examples import three_loop_q08_coefficient_adapter as q08
ADAPTERS["Q08"]=DiagramAdapter(q08.preflight,q08.build,q08.verify)


def archive_report(root,raw,expected_sha):
    from three_loop import exact_coefficient_archive as archive_api
    obj=json.loads(raw)
    families,diagrams,definitions,catalogue,_=inv.load_scope(root)
    g=obj["diagram"]
    require(g in diagrams,"unknown diagram for candidate archive")
    basis=diagrams[g]
    family=basis["family"]
    c=next(c for c in catalogue["families"] if c["family"]==family)
    keys=tuple(inv.parse_key(x,family) for x in c["masters"])
    reference=None
    if obj["status"]=="COMMON_EXACT_COEFFICIENT_REGRESSION_PASS":
        require(g=="Q01","registered reference adapter not implemented")
        reference=reference_q01(root,basis,keys,registry(root))["replay"]["coefficients"]
    dest,manifest=archive_api.materialize(raw,expected_sha,basis,keys,definitions["families"][family],
                         root/"output/three_loop_coefficient_archive_candidates",reference=reference)
    print("COMMON_EXACT_COEFFICIENT_ARCHIVE_CANDIDATE",json.dumps({
        "diagram":g,"coefficient_count":manifest["coefficient_count"],
        "exact_matches":manifest["exact_matches"],"formula_roundtrip_matches":manifest["formula_roundtrip_matches"],
        "polynomial_terms":manifest["polynomial_terms"],"registry_promoted":False,
        "manifest":str(dest/"manifest.json"),
        "sha256":inv.sha((dest/"manifest.json").read_bytes())}),flush=True)
    return dest,manifest


def main(args):
    if args.archive_report:
        require(args.report_sha256 and not args.regression and not args.plan_only,
                "archive-only requires --report-sha256 and no plan/regression flag")
        archive_report(ROOT,inv.read_bytes(args.archive_report),args.report_sha256)
        return 0
    require(args.report_sha256 is None,"--report-sha256 requires --archive-report")
    rows=plan(ROOT,args.diagram,args.regression)
    counts={}
    for row in rows:
        counts[row["status"]]=counts.get(row["status"],0)+1
    print("COMMON_COEFFICIENT_PLAN",json.dumps({"counts":counts,"rows":rows},ensure_ascii=False),flush=True)
    if args.plan_only or (not args.diagram and not args.all_ready):
        return 0
    ready=[r for r in rows if r["status"] in ("READY_REGRESSION_PREFLIGHT_ONLY","READY_PREFLIGHT_ONLY")]
    if not ready:
        print("COMMON_COEFFICIENT_NO_READY_JOB",flush=True)
        return 0 if args.all_ready or all(r["status"]=="ALREADY_REGISTERED" for r in rows) else 2
    for row in ready:
        adapter=ADAPTERS[row["diagram"]]
        job,reference=adapter.build(ROOT,args.regression)
        require(job.diagram==row["diagram"] and job.family==row["family"]
                and len(job.masters)==row["slots"],"adapter job scope differs from plan")
        report=core.run(job,ROOT/"output/three_loop_exact_coefficients",reference=reference,
                 progress=lambda s:print(s,flush=True),verify_inputs=lambda:adapter.verify(ROOT,job))
        path=ROOT/"output/three_loop_exact_coefficients"/job.diagram/report["fingerprint"]/"coefficient_report.json"
        raw=inv.read_bytes(path)
        archive_report(ROOT,raw,inv.sha(raw))
    return 0


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--diagram",choices=inv.EXPECTED_IDS)
    group.add_argument("--all-ready",action="store_true")
    group.add_argument("--archive-report",type=Path)
    parser.add_argument("--report-sha256")
    parser.add_argument("--plan-only",action="store_true")
    parser.add_argument("--regression",action="store_true")
    parser.add_argument("--guard",action="store_true")
    parser.add_argument("--hours",choices=(2,12,24),type=int,default=None)
    args=parser.parse_args()
    if args.guard:
        from examples.three_loop_stage5_vp05_native_resource_guard import supervise
        cmd=[sys.executable,"-u","-m","examples.three_loop_exact_coefficients",
             *[v for v in sys.argv[1:] if v!="--guard"]]
        sys.exit(supervise(cmd,None if args.hours is None else args.hours*3600,ROOT))
    sys.exit(main(args))
