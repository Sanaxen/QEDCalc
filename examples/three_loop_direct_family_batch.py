"""Common direct-coordinate partner pipeline: own trace, exact map, saved FORM reuse.

No Kira launch. A missing reduction is reported explicitly; never substitutes
another diagram's projected coefficients or treats a missing integral as zero.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import sympy as sp
from examples import three_loop_q08_coefficient_prepare as direct
from examples import three_loop_q08_coefficient_adapter as q08
from examples import three_loop_q08_reduction_review as review
from examples import three_loop_projected_amplitude_archive as pa
from examples import three_loop_exact_coefficients as batch

inv,core,require=direct.inv,direct.core,direct.require
ROOT=inv.ROOT
PROFILES={"Q48":{"family":"Q08_full","representative":"Q08","loop_map":{"k":"k","l":"r","r":"l"},"reflection":True},
          "Q02":{"family":"Q02_full","representative":"Q02","loop_map":{"k":"k","l":"l","r":"r"},"reflection":False},
          "Q45":{"family":"Q02_full","representative":"Q02","loop_map":{"k":"l","l":"r","r":"k"},"reflection":True},
          "Q10":{"family":"Q10_full","representative":"Q10","loop_map":{"k":"k","l":"l","r":"r"},"reflection":False},
          "Q50":{"family":"Q10_full","representative":"Q10","loop_map":{"k":"k","l":"l","r":"r"},"reflection":True},
          "Q07":{"family":"Q07_full","representative":"Q07","loop_map":{"k":"k","l":"l","r":"r"},"reflection":False},
          "Q47":{"family":"Q07_full","representative":"Q07","loop_map":{"k":"l","l":"k","r":"r"},"reflection":True},
          "Q22":{"family":"Q22_full","representative":"Q22","loop_map":{"k":"k","l":"l","r":"r"},"reflection":False},
          "Q25":{"family":"Q22_full","representative":"Q22","loop_map":{"k":"l","l":"r","r":"k"},"reflection":True}}
FAMILY_GROUPS={"Q02_full":("Q02","Q45"),"Q10_full":("Q10","Q50"),"Q07_full":("Q07","Q47"),"Q22_full":("Q22","Q25"),
               "Q05_full":("Q05","Q42"),"Q09_full":("Q09","Q49"),"Q18_full":("Q18","Q38"),
               "Q20_full":("Q20","Q40"),"Q17_full":("Q17","Q37"),"Q12_full":("Q12","Q35")}
# Registered representatives and their unique reflected loop permutations.
# Each profile is revalidated against photon endpoints and all denominators.
for family,permutation in {"Q05_full":"rkl","Q09_full":"krl","Q18_full":"krl",
                           "Q20_full":"klr","Q17_full":"lkr","Q12_full":"lrk"}.items():
    representative,partner=FAMILY_GROUPS[family]
    for g,reflection,mapping in ((representative,False,"klr"),(partner,True,permutation)):
        PROFILES[g]={"family":family,"representative":representative,
                     "loop_map":dict(zip("klr",mapping)),"reflection":reflection}


def raw_denominators(topo):
    """Open-line physical denominators, independently checked against the backend."""
    require(topo["closed_fermion_loops"]==0,"not an open-line topology")
    m2=sp.Symbol("m2");out=[]
    for i in range(1,topo["open_vertices"]):
        vec={"p":1,"q":int(i<topo["external_vertex"])}
        for e in topo["photon_edges"]:
            if min(e["a"],e["b"])<=i<max(e["a"],e["b"]):
                vec[e["label"]]=-1
        out.append(m2-direct.momentum_square(vec))
    out.extend(-direct.momentum_square({e["label"]:1}) for e in topo["photon_edges"])
    return tuple(map(sp.expand,out))


def transform(topo,reference,definition,profile):
    n=topo["open_vertices"];reflect=profile["reflection"];loops=profile["loop_map"]
    require(n==reference["open_vertices"] and (n+1-topo["external_vertex"] if reflect else topo["external_vertex"])==reference["external_vertex"]
            and set(loops)==set(loops.values())==set("klr"),"topology/loop mapping mismatch")
    edges=lambda t:sorted((min(e["a"],e["b"]),max(e["a"],e["b"]),e["label"]) for e in t["photon_edges"])
    mapped=sorted((min(a,b),max(a,b),loops[l]) for x,y,l in edges(topo)
                  for a,b in [(n+1-x,n+1-y) if reflect else (x,y)])
    require(mapped==edges(reference),"mapped photon edges differ")
    registered=direct.registered_expressions(definition)
    atoms=tuple(sorted(set().union(*(x.free_symbols for x in registered))-{sp.Symbol("m2"),sp.Symbol("z")},key=str))
    require(len(atoms)==12,"registered coordinate width differs")
    vectors={k:{v:1} for k,v in loops.items()}
    vectors.update(p={"p":1,"q":1} if reflect else {"p":1},q={"q":-1 if reflect else 1})
    def dot(v,w):
        both=v.copy()
        for k,x in w.items():both[k]=both.get(k,0)+x
        return sp.expand((direct.momentum_square(both)-direct.momentum_square(v)-direct.momentum_square(w))/2)
    rules={a:dot(*(vectors[k] for k in str(a).split("__")[1:])) for a in atoms}
    raw=raw_denominators(topo)
    mapped_raw=tuple(sp.expand(x.xreplace(rules)) for x in raw)
    _,_,seed,mapping=direct.solve_coordinates(mapped_raw,registered,atoms,definition["physical_count"])
    # The pullback is invertible on all 12 scalar products (affine in external invariants).
    matrix,_=sp.linear_eq_to_matrix([rules[a] for a in atoms],atoms)
    require(abs(matrix.det())==1,"non-unit scalar-coordinate transform")
    return atoms,raw,registered,rules,mapped_raw,seed,mapping


def context(root,g):
    _,diagrams,defs,_,manifest=inv.load_scope(root);profile=PROFILES[g];basis=diagrams[g]
    require(basis==diagrams[profile["representative"]] and basis["family"]==profile["family"],"basis reuse mismatch")
    definition=defs["families"][basis["family"]]
    tops={x["id"]:x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"]}
    topo=tops[g];formal=next(x for x in manifest["files"] if x["diagram_id"]==g)
    rec=inv.check_input(root,formal,topo);require(rec["status"]=="MATCH","formal input mismatch")
    atoms,raw,registered,rules,mapped_raw,seed,mapping=transform(topo,tops[profile["representative"]],definition,profile)
    code=direct.code_bindings(root)
    for p in ("examples/three_loop_direct_family_batch.py","examples/three_loop_projected_amplitude_archive.py",
              "examples/three_loop_exact_coefficients.py","examples/three_loop_q08_coefficient_adapter.py",
              "examples/three_loop_q08_reduction_review.py","examples/three_loop_q08_exact_reduction.py"):
        code[p]=inv.sha((root/p).read_bytes())
    if profile["family"] in FAMILY_GROUPS:
        p="examples/three_loop_family_reduction_reuse.py";code[p]=inv.sha((root/p).read_bytes())
    sig={"diagram":g,"basis":basis,"formal_input":rec,"topology_sha256":inv.sha(inv.read_bytes(root/inv.TOPOLOGIES)),
         "profile":profile,"scalar_atoms":[str(x) for x in atoms],"scalar_transform":{str(k):str(v) for k,v in rules.items()},
         "raw_to_registered":list(mapping),"seed":list(seed),"physical_sign":(-1)**len(raw),
         "symbols":list(direct.SYMBOLS),"points":[list(p) for p in direct.POINTS],"code":code,"python":sys.version,"sympy":sp.__version__}
    return sig,definition,topo,atoms,raw,registered,rules,mapped_raw


def immutable(path,obj):
    data=pa.formula.compact(obj)
    if path.exists():require(path.read_bytes()==data,"checkpoint conflict: "+str(path))
    else:core.atomic_json(path,obj)


def prepare(root,g):
    from three_loop.canonical_family_bootstrap import topology_physical_denominators
    from three_loop.registry import ThreeLoopRegistry
    from three_loop.projected_trace import build_topology_projected_trace,reduce_projected_trace_to_scalar_products
    from three_loop.onshell import apply_finite_q_onshell,rewrite_to_pq_external_basis
    from three_loop.projector import three_loop_magnetic_projector
    sig,definition,topo,atoms,raw,registered,rules,mapped_raw=context(root,g)
    require(len(raw)==len(topology_physical_denominators(topo)) and
            all(sp.expand(x-y)==0 for x,y in zip(raw,topology_physical_denominators(topo))),"backend physical denominators differ")
    fp=core.digest(sig);out=root/"output/three_loop_coefficient_prepare"/g/fp;out.mkdir(parents=True,exist_ok=True)
    print("DIRECT_FAMILY_PREPARE_START",g,fp,sig["raw_to_registered"],sig["seed"],flush=True)
    field=core.ExactField(sig["symbols"],sig["points"]);sc=out/"scalar_projection.json"
    if sc.exists():
        scalar=inv.read_json(sc)
        print("DIRECT_FAMILY_SCALAR_RESUMED",g,flush=True)
    else:
        D,z=sp.symbols("D z");t=time.perf_counter()
        trace=build_topology_projected_trace(ThreeLoopRegistry.from_json(root/inv.TOPOLOGIES).get(g),D=D,z=z)
        require(trace.diagram_id==g,"wrong trace diagram")
        print("DIRECT_FAMILY_PROJECTOR_BUILT",g,time.perf_counter()-t,flush=True)
        red=reduce_projected_trace_to_scalar_products(trace,D_name="D")
        require(red.diagram_id==g and red.expression.has(z),"wrong finite-q trace")
        print("DIRECT_FAMILY_TRACE_COMPLETE",g,time.perf_counter()-t,flush=True)
        expr=rewrite_to_pq_external_basis(apply_finite_q_onshell(red.expression,expand_result=True).expression,
                    expand_result=True).expression.xreplace({D:sp.Symbol("d")})
        rows=[]
        for powers,coeff in sp.Poly(expr,*atoms,domain="EX").terms():
            v=field.exact(coeff)
            if v:rows.append({"powers":list(powers),"rational":field.encode(v)})
        scalar={"diagram":g,"fingerprint":fp,"rows":rows,"rows_sha256":core.digest(rows),"elapsed_seconds":time.perf_counter()-t}
        immutable(sc,scalar)
    require(scalar["diagram"]==g and scalar["fingerprint"]==fp and scalar["rows_sha256"]==core.digest(scalar["rows"]),"scalar receipt mismatch")
    parts=[];seen=set()
    for r in scalar["rows"]:
        k=tuple(r["powers"]);v=field.decode(r["rational"])
        require(len(k)==12 and all(type(x) is int and x>=0 for x in k) and k not in seen and bool(v),"invalid scalar checkpoint")
        seen.add(k);parts.append(v.as_expr()*sp.prod(a**p for a,p in zip(atoms,k)))
    require(bool(parts),"empty scalar projection")
    m2,m=sp.symbols("m2 m");mass={m2:m**2}
    expr=sp.expand(sp.Add(*parts).xreplace(rules).xreplace(mass))
    rows,seed,mapping,sign=direct.map_numerator(expr,atoms,[e.xreplace(mass) for e in mapped_raw],
                                                [e.xreplace(mass) for e in registered],definition["physical_count"],field)
    require(list(seed)==sig["seed"] and list(mapping)==sig["raw_to_registered"] and sign==sig["physical_sign"],"mapped coordinates changed")
    cp=out/"canonical_projection.json"
    canonical={"diagram":g,"family":sig["basis"]["family"],"fingerprint":fp,"rows":rows,"rows_sha256":core.digest(rows),"scalar_sha256":inv.sha(sc.read_bytes())}
    immutable(cp,canonical)
    report={"status":"DIRECT_FAMILY_DEMAND_READY","diagram":g,"signature":sig,"fingerprint":fp,
            "scalar_term_count":len(parts),"canonical_target_count":len(rows),
            "canonical_projection_sha256":inv.sha(cp.read_bytes()),"scalar_projection_sha256":inv.sha(sc.read_bytes()),
            "registry_promoted":False,"physical_normalization_reconciled":False}
    rp=out/"prepare_report.json";immutable(rp,report)
    require(context(root,g)[0]==sig,"source changed during prepare")
    records=[pa.formal_source(root,sig["formal_input"])]+[pa.source(root,p.relative_to(root)) for p in (rp,cp,sc)]
    can=[{**r,"nonzero":True,"modular_residues":[field.residue(field.decode(r["rational"]),p) for p in field.points]} for r in rows]
    source=[{"indices":r["powers"],"rational":r["rational"]} for r in scalar["rows"]]
    d,z=sp.symbols("d z")
    obj=pa.build_archive(g,sig["basis"],definition,sig["formal_input"],topo,three_loop_magnetic_projector(D=d,z=z),field,records,
            {"source_kind":g+" own projected scalar trace; exact transformed coordinates","preparation_fingerprint":fp,
             "coordinate_conversion":{"profile":sig["profile"],"scalar_transform":sig["scalar_transform"],
                "raw_to_registered":sig["raw_to_registered"],"seed":sig["seed"],"physical_sign":sign,
                "registered_expression_m2_replaced_by_m_squared":True},"archive_generator_sha256":inv.sha(Path(pa.__file__).read_bytes())},
            canonical=can,scalar=source,scalar_atoms=sig["scalar_atoms"])
    dest,manifest=pa.materialize(obj,root/pa.OUTPUT)
    print("DIRECT_FAMILY_PROJECTED_ARCHIVE",json.dumps({"diagram":g,"counts":manifest["counts"],
          "manifest":str(dest/"manifest.json"),"json":str(dest/(g+".json")),"manifest_sha256":inv.sha((dest/"manifest.json").read_bytes())}),flush=True)
    return report,canonical,out


def reuse_report(root,report,canonical,out):
    g=report["diagram"];family=report["signature"]["basis"]["family"]
    require(family==q08.F,"no approved saved FORM provider")
    _,_,defs,cat,_=inv.load_scope(root);keys=tuple(inv.parse_key(x,family) for x in next(c for c in cat["families"] if c["family"]==family)["masters"])
    targets={tuple(r["indices"]) for r in canonical["rows"]}
    required=[q08.PIN,q08.FORM,q08.FORM.parent/"masters",q08.FORM.parent/"masters.final",
              q08.reduction.JOB/"config/integralfamilies.yaml",q08.reduction.JOB/"config/kinematics.yaml"]
    missing=[p.as_posix() for p in required if not (root/p).is_file()]
    if missing:
        result={"status":"BLOCKED_MISSING_SAVED_FORM","missing_files":missing}
    else:
        rec=q08.receipt(inv.read_bytes(root/q08.PIN))
        require(inv.sha(inv.read_bytes(root/q08.FORM))==rec["form_sha256"] and
                review.compare_config(root/q08.reduction.JOB,defs["families"][family],defs["kinematics_yaml"]),"saved FORM/config changed")
        for n in ("masters","masters.final"):
            p=q08.FORM.parent/n
            require(inv.sha(inv.read_bytes(root/p))==q08.MASTER_SHA and inv.key_file(root/p,family,allow_kira_comment=True)==set(keys),"saved master list mismatch")
        coverage=inv.audit_form_graph(root/q08.FORM,family,set(keys),targets)
        result={"status":"SAVED_FORM_CLOSURE_PASS" if coverage["closure"] else "SAVED_FORM_CLOSURE_GAPS",
                "coverage":coverage,"saved_form_sha256":q08.FORM_SHA,
                "source_files":{p.as_posix():inv.pinned_record(root,root/p) for p in required}}
    result.update(diagram=g,preparation_fingerprint=report["fingerprint"],target_count=len(targets),
                  solver_executed=False,registry_promoted=False)
    # A loss of a host file on a later run is a new review, not an overwrite.
    dest=out/("reuse_"+core.digest(result)+".json");immutable(dest,result)
    print("DIRECT_FAMILY_REUSE_REVIEW",json.dumps({"path":str(dest),**result}),flush=True)
    return result,keys


def synthesize(root,g,report,canonical,out,reuse,keys,rules,zeros):
    sig=report["signature"];family=sig["basis"]["family"];field=core.ExactField(sig["symbols"],sig["points"])
    raw={tuple(r["indices"]):[(field.decode(r["rational"]).as_expr(),1)] for r in canonical["rows"]}
    files=dict(reuse["source_files"])
    for name in ("prepare_report.json","scalar_projection.json","canonical_projection.json"):
        p=out/name;files[p.relative_to(root).as_posix()]=inv.pinned_record(root,p)
    def verify():
        require(context(root,g)[0]==sig,"preparation signature changed")
        for p in files.values():require(inv.sha(inv.read_bytes(root/p["path"]))==p["sha256"],"bound source changed")
    job=core.CoefficientJob(g,family,sig["basis"]["basis_id"],keys,tuple(sig["symbols"]),tuple(tuple(x) for x in sig["points"]),
            len(raw),frozenset(raw),raw,rules,frozenset(zeros),
            {"basis":sig["basis"],"preparation_signature":sig,"preparation_fingerprint":report["fingerprint"],
             "source_files":files,"reuse_review":reuse,"direct_canonical_projection":True,
             "source_scalar_term_count":report["scalar_term_count"],"physical_normalization_reconciled":False,
             "native_count_semantics":"own canonical rows; identity bridge"})
    verify()
    res=core.run(job,root/"output/three_loop_exact_coefficients",progress=lambda s:print(s,flush=True),verify_inputs=verify)
    path=root/"output/three_loop_exact_coefficients"/g/res["fingerprint"]/"coefficient_report.json"
    b=inv.read_bytes(path);batch.archive_report(root,b,inv.sha(b))
    return 0


def run_family(root,diagrams,prepare_only=False):
    from examples import three_loop_family_reduction_reuse as family_reuse
    diagrams=tuple(diagrams);require(bool(diagrams),"no diagrams selected")
    family=PROFILES[diagrams[0]]["family"]
    require(all(PROFILES[g]["family"]==family for g in diagrams),"mixed family batch")
    registered=batch.registry(root);prepared={}
    for g in diagrams:
        if g in registered:
            print("DIRECT_FAMILY_ALREADY_REGISTERED",g,flush=True)
        else:
            prepared[g]=prepare(root,g)
    if not prepared or prepare_only:return 0
    report0=next(iter(prepared.values()))[0];sig=report0["signature"]
    field=core.ExactField(sig["symbols"],sig["points"])
    require(all(p[0]["signature"]["symbols"]==sig["symbols"] and p[0]["signature"]["points"]==sig["points"]
                for p in prepared.values()),"different coefficient fields")
    targets={g:{tuple(r["indices"]) for r in p[1]["rows"]} for g,p in prepared.items()}
    reuse,keys,rules,zeros=family_reuse.review_family(root,family,targets,field)
    for g,(report,canonical,out) in prepared.items():
        covered=reuse["individual_coverage"][g]
        if not covered["closure"]:
            print("DIRECT_FAMILY_UNRESOLVED",g,len(covered["unresolved_targets"]),flush=True)
            continue
        rr,zz=family_reuse.reachable_graph(set(keys),rules,zeros,targets[g])
        individual={**reuse,"status":"SAVED_FORM_CLOSURE_PASS","target_count":len(targets[g]),
                    "diagram":g,"preparation_fingerprint":report["fingerprint"],"diagram_coverage":covered}
        synthesize(root,g,report,canonical,out,individual,keys,rr,zz)
    return 0 if reuse["coverage"]["closure"] else 2


def main(root,g,prepare_only=False):
    if PROFILES[g]["family"] in FAMILY_GROUPS:
        return run_family(root,(g,),prepare_only)
    if g in batch.registry(root):
        print("DIRECT_FAMILY_ALREADY_REGISTERED",g,flush=True);return 0
    report,canonical,out=prepare(root,g)
    if prepare_only:return 0
    reuse,keys=reuse_report(root,report,canonical,out)
    if reuse["status"]!="SAVED_FORM_CLOSURE_PASS":return 2
    from three_loop.master_coefficient_api import load_reduction_graph
    family=report["signature"]["basis"]["family"]
    masters,rules,zeros=load_reduction_graph(root/q08.FORM,root/q08.FORM.parent/"masters.final",family)
    require(masters==set(keys) and len(rules)==129 and len(zeros)==74,"approved graph differs")
    return synthesize(root,g,report,canonical,out,reuse,keys,rules,zeros)


if __name__=="__main__":
    p=argparse.ArgumentParser();group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--diagram",choices=PROFILES);group.add_argument("--family",choices=FAMILY_GROUPS)
    p.add_argument("--prepare-only",action="store_true")
    p.add_argument("--guard",action="store_true");p.add_argument("--hours",type=int,choices=(2,12,24))
    args=p.parse_args()
    if args.guard:
        from examples.three_loop_stage5_vp05_native_resource_guard import supervise
        sys.exit(supervise([sys.executable,"-u","-m","examples.three_loop_direct_family_batch",*[x for x in sys.argv[1:] if x!="--guard"]],
                           None if args.hours is None else args.hours*3600,ROOT))
    sys.exit(run_family(ROOT,FAMILY_GROUPS[args.family],args.prepare_only) if args.family else main(ROOT,args.diagram,args.prepare_only))
