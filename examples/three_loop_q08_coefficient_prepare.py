"""Q08 direct registered-coordinate demand preparation, no solver.

Q08 has repeated physical propagators. Express its own finite-q scalar trace
in the exact registered 12-propagator coordinates with the native-to-Kira
sign and repeated powers explicit. Preserve native m; no physical rescaling.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time

import sympy as sp
from examples import three_loop_coefficient_inventory as inv
from three_loop import exact_master_coefficient_api as core

ROOT=inv.ROOT
G="Q08"
F="Q08_full"
require=inv.require
SYMBOLS=("d","m","z")
POINTS=((1000003,17,3,7),(1000033,19,5,11),(1000037,23,7,13))


def solve_coordinates(raw,registered,atoms,physical_count):
    """Derive exact signed raw physical map and inverse linear substitution."""
    raw=tuple(raw);registered=tuple(registered);atoms=tuple(atoms)
    require(len(atoms)==len(registered) and 0<physical_count<=len(atoms),"bad coordinate scope")
    mapping=[]
    for expr in raw:
        hits=[i for i,p in enumerate(registered[:physical_count]) if sp.expand(expr+p)==0]
        require(len(hits)==1,"native physical propagator has no unique signed match")
        mapping.append(hits[0])
    require(set(mapping)==set(range(physical_count)),"physical propagator coverage mismatch")
    seed=tuple(mapping.count(i) for i in range(len(registered)))
    P=sp.symbols("P1:"+str(len(atoms)+1))
    matrix,offset=sp.linear_eq_to_matrix([x-y for x,y in zip(registered,P)],atoms)
    require(matrix.rank()==len(atoms),"registered scalar-product rank deficient")
    solution=matrix.inv()*offset
    rules=dict(zip(atoms,solution))
    require(all(sp.expand(x.xreplace(rules)-p)==0 for x,p in zip(registered,P)),
            "inverse coordinate identity failed")
    return P,rules,seed,tuple(i+1 for i in mapping)


def map_numerator(expr,atoms,raw,registered,physical_count,field):
    P,rules,seed,mapping=solve_coordinates(raw,registered,atoms,physical_count)
    poly=sp.Poly(sp.expand(expr.xreplace(rules)),*P,domain="EX")
    rows=[]
    sign=(-1)**len(raw)
    for powers,coefficient in poly.terms():
        value=field.exact(sign*coefficient)
        if value:
            rows.append({"indices":[a-b for a,b in zip(seed,powers)],"rational":field.encode(value)})
    rows.sort(key=lambda x:x["indices"])
    require(bool(rows),"empty projected demand")
    return rows,seed,mapping,sign


def momentum_square(vec):
    """Independent exact expansion in the finite-q (p,q) scalar basis."""
    m2,z=sp.symbols("m2 z")
    ext={("p","p"):m2,("p","q"):-z*m2/2,("q","q"):z*m2}
    def dot(a,b):
        pair=tuple(sorted((a,b)))
        return ext.get(pair,sp.Symbol("SP__"+"__".join(pair)))
    return sp.expand(sum(a*b*dot(u,v) for u,a in vec.items() for v,b in vec.items()))


def registered_expressions(definition):
    out=[]
    for row in definition["propagators"]:
        momentum=row["momentum"];terms=re.findall(r"[+-]?[klrpq]",momentum)
        require("".join(terms)==momentum and len({x[-1] for x in terms})==len(terms)
                and row["mass"] in ("m2","0"),"unsupported registered momentum")
        vec={s[-1]:(-1 if s.startswith("-") else 1) for s in terms}
        out.append(sp.expand(momentum_square(vec)-(sp.Symbol("m2") if row["mass"]=="m2" else 0)))
    return tuple(out)


def code_bindings(root):
    paths=[p for directory in ("three_loop","qedcalc") for p in (root/directory).rglob("*.py")]
    paths.extend(root/p for p in ("examples/three_loop_q08_coefficient_prepare.py",
                                  "examples/three_loop_coefficient_inventory.py"))
    return {p.relative_to(root).as_posix():inv.sha(p.read_bytes()) for p in sorted(set(paths))}


def context(root):
    from three_loop.canonical_family_bootstrap import SP_BASIS,topology_physical_denominators
    from three_loop.q08_kira_backend import q08_kira_inverse_propagator_expressions,Q08_RAW_TO_UNIQUE
    families,diagrams,definitions,catalogue,manifest=inv.load_scope(root)
    basis=diagrams[G];definition=definitions["families"][F]
    require(basis==families[F] and basis["master_count"]==12 and definition["physical_count"]==7,
            "registered Q08 scope mismatch")
    topo=next(x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"] if x["id"]==G)
    formal=next(x for x in manifest["files"] if x["diagram_id"]==G)
    rec=inv.check_input(root,formal,topo)
    require(rec["status"]=="MATCH","Q08 formal input mismatch")
    raw=tuple(topology_physical_denominators(topo))
    registered=registered_expressions(definition)
    require(len(raw)==9 and all(sp.expand(x-y)==0 for x,y in zip(registered,q08_kira_inverse_propagator_expressions())),
            "registered Q08 backend mismatch")
    _,_,seed,mapping=solve_coordinates(raw,registered,SP_BASIS,7)
    require(mapping==Q08_RAW_TO_UNIQUE and seed==(1,3,1,1,1,1,1,0,0,0,0,0),
            "Q08 repeated propagator seed changed")
    keys=tuple(inv.parse_key(x,F) for x in next(c for c in catalogue["families"] if c["family"]==F)["masters"])
    sig={"diagram":G,"basis":basis,"formal_input":rec,"topologies_sha256":inv.sha(inv.read_bytes(root/inv.TOPOLOGIES)),
         "raw_to_registered":list(mapping),"seed":list(seed),"physical_sign":-1,
         "symbols":list(SYMBOLS),"points":[list(p) for p in POINTS],
         "code":code_bindings(root),"sympy":sp.__version__,"python":sys.version}
    return sig,keys,SP_BASIS,raw,registered


def scalar_checkpoint(root,sig,atoms,out,field):
    path=out/"scalar_projection.json";fp=core.digest(sig)
    if path.exists():
        obj=inv.read_json(path)
        require(obj["fingerprint"]==fp and obj["rows_sha256"]==core.digest(obj["rows"]),"scalar checkpoint mismatch")
        print("Q08_SCALAR_CHECKPOINT_RESUMED",flush=True)
    else:
        from three_loop.registry import ThreeLoopRegistry
        from three_loop.projected_trace import build_topology_projected_trace,reduce_projected_trace_to_scalar_products
        from three_loop.onshell import apply_finite_q_onshell,rewrite_to_pq_external_basis
        t=time.perf_counter();D,z=sp.symbols("D z")
        projected=build_topology_projected_trace(ThreeLoopRegistry.from_json(root/inv.TOPOLOGIES).get(G),D=D,z=z)
        require(projected.diagram_id==G,"wrong projected diagram")
        print("Q08_PROJECTOR_BUILT",time.perf_counter()-t,flush=True)
        scalar=reduce_projected_trace_to_scalar_products(projected,D_name="D")
        require(scalar.diagram_id==G and scalar.expression.has(z),"wrong finite-q trace")
        print("Q08_SCALAR_TRACE_COMPLETE",time.perf_counter()-t,flush=True)
        expr=apply_finite_q_onshell(scalar.expression,expand_result=True).expression
        expr=rewrite_to_pq_external_basis(expr,expand_result=True).expression.xreplace({D:sp.Symbol("d")})
        poly=sp.Poly(expr,*atoms,domain="EX")
        rows=[]
        for powers,coeff in poly.terms():
            v=field.exact(coeff)
            if v:
                rows.append({"powers":list(powers),"rational":field.encode(v)})
        require(bool(rows),"empty scalar trace")
        obj={"diagram":G,"fingerprint":fp,"rows":rows,"rows_sha256":core.digest(rows),
             "elapsed_seconds":time.perf_counter()-t}
        core.atomic_json(path,obj)
        print("Q08_SCALAR_CHECKPOINT_SAVED",len(rows),flush=True)
    require(obj["diagram"]==G,"scalar diagram mismatch")
    expr=0;seen=set()
    for row in obj["rows"]:
        powers=tuple(row["powers"])
        require(len(powers)==len(atoms) and all(type(x) is int and x>=0 for x in powers) and powers not in seen,
                "bad scalar powers")
        seen.add(powers);v=field.decode(row["rational"])
        require(bool(v),"zero scalar coefficient")
        expr+=v.as_expr()*sp.prod(a**p for a,p in zip(atoms,powers))
    require(bool(seen),"empty scalar checkpoint")
    return expr,path,len(seen)


def main(root=ROOT):
    sig,keys,atoms,raw,registered=context(root)
    fp=core.digest(sig);out=root/"output/three_loop_coefficient_prepare"/G/fp
    out.mkdir(parents=True,exist_ok=True)
    print("Q08_PREPARE_START",json.dumps({"fingerprint":fp,"seed":sig["seed"],"output":str(out)}),flush=True)
    field=core.ExactField(sig["symbols"],sig["points"])
    scalar,scalar_path,scalar_count=scalar_checkpoint(root,sig,atoms,out,field)
    # Backend uses invariant m2; the native projected coefficient field uses m.
    m2=sp.Symbol("m2");m=sp.Symbol("m")
    rows,seed,mapping,sign=map_numerator(scalar,atoms,[e.xreplace({m2:m**2}) for e in raw],
        [e.xreplace({m2:m**2}) for e in registered],7,field)
    require(list(seed)==sig["seed"] and list(mapping)==sig["raw_to_registered"] and sign==sig["physical_sign"],
            "canonical mapping mismatch")
    canonical={"diagram":G,"family":F,"fingerprint":fp,"rows":rows,"rows_sha256":core.digest(rows),
               "scalar_sha256":inv.sha(scalar_path.read_bytes())}
    cp=out/"canonical_projection.json"
    if cp.exists():
        require(inv.read_json(cp)==canonical,"canonical checkpoint conflicts")
    else:
        core.atomic_json(cp,canonical)
    targets=[row["indices"] for row in rows]
    target_path=out/"canonical_targets.txt"
    target_bytes=("".join(F+"["+(",".join(map(str,k)))+"]\n" for k in targets)).encode("ascii")
    if target_path.exists():
        require(target_path.read_bytes()==target_bytes,"canonical targets conflict")
    else:
        target_path.write_bytes(target_bytes)
    projects=inv.discover_projects(root,[F])[F]
    sig_after,keys_after,_,_,_=context(root)
    require(sig_after==sig and keys_after==keys,"Q08 inputs changed during preparation")
    # Candidate inventory only: neither presence of a FORM file nor master list proves coverage.
    report={"status":"Q08_CANONICAL_DEMAND_READY_REDUCTION_REVIEW_REQUIRED","diagram":G,"family":F,
            "basis_id":sig["basis"]["basis_id"],"fingerprint":fp,"signature":sig,
            "master_count":len(keys),"scalar_term_count":scalar_count,"canonical_target_count":len(rows),
            "canonical_projection_sha256":inv.sha(cp.read_bytes()),"canonical_targets_sha256":inv.sha(target_bytes),
            "canonical_targets":targets,"existing_project_candidates":projects,
            "exact_reduction_coverage_verified":False,"coefficient_synthesis_performed":False,
            "registry_promoted":False,"physical_normalization_reconciled":False}
    path=out/"prepare_report.json"
    if path.exists():
        require(inv.read_json(path)==report,"Q08 prepare report conflicts")
    else:
        core.atomic_json(path,report)
    print("Q08_PREPARE_RESULT",json.dumps({k:report[k] for k in ("status","master_count","scalar_term_count","canonical_target_count")}),flush=True)
    print("Q08_PREPARE_REPORT",json.dumps({"path":str(path),"sha256":inv.sha(path.read_bytes())}),flush=True)
    return 0


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--guard",action="store_true")
    p.add_argument("--hours",choices=(2,12,24),type=int,default=None)
    args=p.parse_args()
    if args.guard:
        from examples.three_loop_stage5_vp05_native_resource_guard import supervise
        sys.exit(supervise([sys.executable,"-u","-m","examples.three_loop_q08_coefficient_prepare"],
                          None if args.hours is None else args.hours*3600,ROOT))
    sys.exit(main())
