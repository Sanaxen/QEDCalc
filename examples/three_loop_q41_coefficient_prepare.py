"""Guarded Q41 demand preparation in the registered Q01 coordinates.

Compute Q41's own finite-q projected numerator, not Q01's coefficient vector.
Reuse only a verified denominator map and the pinned Q01 FORM graph. No Kira
launch, coefficient promotion, or physical normalization claim.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import sympy as sp

from examples import three_loop_coefficient_inventory as inv
from three_loop import exact_master_coefficient_api as core
from examples import three_loop_exact_coefficients as batch

ROOT=inv.ROOT
G="Q41"
F="Q01_full"
require=inv.require


def transform_scalar_products(expr,witness):
    """Simultaneous bilinear substitution, candidate -> reference."""
    loops=witness["loop_momentum_transform"]
    require(set(loops)==set("klr") and {v.lstrip("-") for v in loops.values()}==set("klr")
            and all(v in ("k","l","r","-k","-l","-r") for v in loops.values()),"invalid loop map")
    reflected=witness["reflection"]
    require(type(reflected) is bool and witness["external_momentum_transform"]==
            ({"p":"p+q","q":"-q"} if reflected else {"p":"p","q":"q"})
            and sorted(witness["physical_propagator_permutation"])==list(range(1,10)),
            "invalid external/permutation map")
    mapping={k:((v.lstrip("-"),-1 if v.startswith("-") else 1),) for k,v in loops.items()}
    mapping.update({"p":(("p",1),("q",1)) if reflected else (("p",1),),
                    "q":(("q",-1 if reflected else 1),)})
    subs={}
    for atom in expr.free_symbols:
        name=str(atom)
        if not name.startswith("SP__"):
            continue
        parts=name.split("__")
        require(len(parts)==3 and all(x in mapping for x in parts[1:]),"unexpected scalar product "+name)
        subs[atom]=sum(a*b*sp.Symbol("SP__"+"__".join(sorted((u,v))))
                       for u,a in mapping[parts[1]] for v,b in mapping[parts[2]])
    return sp.expand(expr.xreplace(subs))


def code_bindings(root):
    paths=[p for directory in ("three_loop","qedcalc") for p in (root/directory).rglob("*.py")]
    paths.extend(root/p for p in ("examples/three_loop_q41_coefficient_prepare.py",
                 "examples/three_loop_coefficient_inventory.py","examples/three_loop_q01_coefficient_archive.py",
                 "examples/three_loop_exact_coefficients.py"))
    return {p.relative_to(root).as_posix():inv.sha(p.read_bytes()) for p in sorted(set(paths))}


def context(root):
    from three_loop.canonical_family_bootstrap import q01_reuse_witness
    from examples import three_loop_q01_coefficient_archive as old
    families,diagrams,definitions,catalogue,manifest=inv.load_scope(root)
    basis=families[F]
    require(diagrams[G]==basis and set(basis["diagram_ids"])=={"Q01",G},"unexpected Q41 basis")
    keys=tuple(inv.parse_key(x,F) for x in next(c for c in catalogue["families"] if c["family"]==F)["masters"])
    registered=batch.reference_q01(root,basis,keys,batch.registry(root))
    checked=old.verify_current_inputs(root,catalogue,definitions)
    require(checked["files"]==registered["replay"]["signature"]["source_files"],"FORM provenance mismatch")
    topology={x["id"]:x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"]}
    formal=next(x for x in manifest["files"] if x["diagram_id"]==G)
    input_rec=inv.check_input(root,formal,topology[G])
    require(input_rec["status"]=="MATCH","Q41 formal input mismatch")
    witness=q01_reuse_witness(topology[G],topology["Q01"])
    require(witness is not None,"no exact denominator map to Q01")
    sig={"diagram":G,"basis":basis,"formal_input":input_rec,"witness":witness,
         "topologies_sha256":inv.sha(inv.read_bytes(root/inv.TOPOLOGIES)),
         "source_files":checked["files"],"registered_q01_sha256":batch.Q01_ARCHIVE_SHA,
         "symbols":registered["replay"]["signature"]["symbols"],
         "points":registered["replay"]["signature"]["points"],
         "code":code_bindings(root),"sympy":sp.__version__,"python":sys.version}
    return sig,keys


def native_rows(root,sig,out):
    from three_loop.registry import ThreeLoopRegistry
    from three_loop.projected_trace import build_topology_projected_trace,reduce_projected_trace_to_scalar_products
    from three_loop.onshell import apply_finite_q_onshell,rewrite_to_pq_external_basis
    from three_loop.integral_mapping import q01_scalar_numerator_to_integrals
    field=core.ExactField(sig["symbols"],sig["points"])
    fp=core.digest(sig)
    path=out/"native_projection.json"
    if path.exists():
        obj=inv.read_json(path)
        require(obj["fingerprint"]==fp and obj["rows_sha256"]==core.digest(obj["rows"]),"native checkpoint mismatch")
        print("Q41_NATIVE_CHECKPOINT_RESUMED",flush=True)
    else:
        t=time.perf_counter()
        topology=ThreeLoopRegistry.from_json(root/inv.TOPOLOGIES).get(G)
        D,z=sp.symbols("D z")
        projected=build_topology_projected_trace(topology,D=D,z=z)
        require(projected.diagram_id==G,"wrong projection diagram")
        print("Q41_PROJECTOR_BUILT",time.perf_counter()-t,flush=True)
        scalar=reduce_projected_trace_to_scalar_products(projected,D_name="D")
        require(scalar.diagram_id==G and scalar.expression.has(z),"wrong finite-q scalar trace")
        print("Q41_SCALAR_TRACE_COMPLETE",time.perf_counter()-t,flush=True)
        expr=apply_finite_q_onshell(scalar.expression,expand_result=True).expression
        expr=rewrite_to_pq_external_basis(expr,expand_result=True).expression
        expr=transform_scalar_products(expr,sig["witness"])
        combination=q01_scalar_numerator_to_integrals(expr)
        rows=[]
        for index,coeff in sorted(combination.terms.items(),key=lambda item:item[0].as_tuple()):
            v=field.exact(coeff.xreplace({D:sp.Symbol("d")}))
            if v:
                rows.append({"indices":list(index.as_tuple()),"rational":field.encode(v)})
        require(bool(rows),"empty native projection requires review")
        obj={"diagram":G,"fingerprint":fp,"rows":rows,"rows_sha256":core.digest(rows),
             "elapsed_seconds":time.perf_counter()-t,"source_scope":"Q41 own projected scalar numerator"}
        core.atomic_json(path,obj)
        print("Q41_NATIVE_CHECKPOINT_SAVED",len(rows),flush=True)
    require(obj["diagram"]==G,"native checkpoint diagram mismatch")
    keys=[inv.tuple12(row["indices"]) for row in obj["rows"]]
    require(keys==sorted(set(keys)) and bool(keys),"invalid native indices")
    for row in obj["rows"]:
        require(bool(field.decode(row["rational"])),"zero native coefficient")
    return obj


def main(root=ROOT):
    # The accepted host receipt is independent of later wrapper/policy edits.
    # Do not accidentally repeat the expensive completed trace when re-invoked.
    from examples import three_loop_q41_coefficient_adapter as approved
    if (root/approved.REPORT).exists():
        obj=approved.receipt(inv.read_bytes(root/approved.REPORT))
        approved.verify_sources(root,obj["signature"])
        print("Q41_APPROVED_PREPARATION_REUSED",json.dumps({
            "status":obj["status"],"native_count":obj["native_count"],
            "canonical_target_count":obj["canonical_target_count"],
            "report":str(root/approved.REPORT),"sha256":approved.REPORT_SHA}),flush=True)
        return 0
    from three_loop.kira_isp_bridge import expand_qedcalc_integral_to_kira
    sig,keys=context(root)
    fp=core.digest(sig)
    out=root/"output/three_loop_coefficient_prepare"/G/fp
    out.mkdir(parents=True,exist_ok=True)
    print("Q41_PREPARE_START",json.dumps({"fingerprint":fp,"witness":sig["witness"],"output":str(out)}),flush=True)
    native=native_rows(root,sig,out)
    targets=set();expanded=0
    for row in native["rows"]:
        for term in expand_qedcalc_integral_to_kira(tuple(row["indices"])).terms:
            targets.add(term.kira_indices)
            expanded+=1
    require(bool(targets),"empty canonical target set")
    graph=inv.audit_form_graph(root/sig["source_files"]["form"]["path"],F,set(keys),targets)
    sig_after,keys_after=context(root)
    require(sig_after==sig and keys_after==keys,"source binding changed during preparation")
    report={"status":"Q41_DEMAND_COVERED_NOT_COEFFICIENT_PROOF" if graph["closure"] else "Q41_DEMAND_REDUCTION_GAPS",
            "diagram":G,"family":F,"basis_id":sig["basis"]["basis_id"],
            "fingerprint":fp,"signature":sig,"native_count":len(native["rows"]),
            "native_sha256":inv.sha((out/"native_projection.json").read_bytes()),
            "canonical_target_count":len(targets),"expanded_bridge_terms":expanded,
            "canonical_targets":[list(k) for k in sorted(targets)],"form_coverage":graph,
            "coefficient_synthesis_performed":False,"registry_promoted":False,
            "physical_normalization_reconciled":False}
    path=out/"prepare_report.json"
    if path.exists():
        require(inv.read_json(path)==report,"existing prepare report differs")
    else:
        core.atomic_json(path,report)
    print("Q41_PREPARE_RESULT",json.dumps({k:report[k] for k in
          ("status","native_count","canonical_target_count","expanded_bridge_terms","form_coverage")}),flush=True)
    print("Q41_PREPARE_REPORT",json.dumps({"path":str(path),"sha256":inv.sha(path.read_bytes())}),flush=True)
    return 0


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--guard",action="store_true")
    p.add_argument("--hours",choices=(2,12,24),type=int,default=None)
    args=p.parse_args()
    if args.guard:
        from examples.three_loop_stage5_vp05_native_resource_guard import supervise
        sys.exit(supervise([sys.executable,"-u","-m","examples.three_loop_q41_coefficient_prepare"],
                          None if args.hours is None else args.hours*3600,ROOT))
    sys.exit(main())
