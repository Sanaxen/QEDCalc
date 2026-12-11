"""VP05 quadratic exact-domain solve, preserving original orbit checkpoints."""
import json, runpy, time
from sympy.polys.matrices import DomainMatrix
from examples import three_loop_stage5_vp05_203_linear_joint as joint
from examples import three_loop_stage5_vp05_203_quadratic_external as original
sp=joint.sp
previous=joint.solve

def exact_solve(rows,masters):
    unknown=sorted(set().union(*(set(r) for r in rows))-masters)
    known=sorted(set().union(*(set(r) for r in rows))&masters)
    cols=unknown+known
    index={k:i for i,k in enumerate(cols)}
    entries={i:{index[k]:sp.sympify(v) for k,v in r.items()} for i,r in enumerate(rows)}
    symbols=sorted(set().union(*(v.free_symbols for r in entries.values() for v in r.values())),key=str)
    field=sp.QQ.frac_field(*symbols) if symbols else sp.QQ
    A=DomainMatrix.from_dict_sympy(len(rows),len(cols),entries).convert_to(field)
    start=time.monotonic()
    R,piv=A.rref(method="GJ")
    print("VP05_DOMAIN_GJ",json.dumps({"rank":len(piv),"elapsed_s":time.monotonic()-start}),flush=True)
    start=time.monotonic()
    S,den,q=A.rref_den(method="FF")
    # Exact cross multiplication, not sampled evaluation.
    if q!=piv or S.convert_to(field).to_dok() != R.scalarmul(field.convert(den,S.domain)).to_dok():
        raise RuntimeError("Exact domain cross-check")
    print("VP05_DOMAIN_FF",json.dumps({"rank":len(q),"elapsed_s":time.monotonic()-start,"exact_match":True}),flush=True)
    dok=R.to_dok()
    rank=len(piv);nrank=sum(c<len(unknown) for c in piv)
    if rank!=nrank:raise RuntimeError("Candidate-only relation requires review")
    rules={}
    for i,c in enumerate(piv):
        if c>=len(unknown):continue
        if any(dok.get((i,h),field.zero) for h in range(len(unknown)) if h!=c):continue
        rules[unknown[c]]={k:field.to_sympy(-dok[i,h]) for h,k in enumerate(cols) if h>=len(unknown) and (i,h) in dok}
    # Replay every original row against the computed RREF using pivot coordinates.
    for i,row in enumerate(A.to_list()):
        for h in range(len(cols)):
            if row[h]!=sum((row[c]*dok.get((j,h),field.zero) for j,c in enumerate(piv)),field.zero):
                raise RuntimeError("Original equation replay")
    print("VP05_DOMAIN_EXACT_RULES",json.dumps({"rows":len(rows),"columns":len(cols),"rank":rank,"unknown_rank":nrank,"original_replay":True,"rules":[[list(k),joint.p.encode(v)] for k,v in sorted(rules.items())],"free_unknowns":[list(k) for i,k in enumerate(unknown) if i not in piv]}),flush=True)
    return rules,unknown,known,rank,nrank

def dispatch(rows,masters):
    if len(rows)==123:
        return exact_solve(rows,masters)
    return previous(rows,masters)

if __name__=="__main__":
    joint.solve=dispatch
    try:
        runpy.run_module(original.__name__,run_name="__main__",alter_sys=True)
    finally:
        joint.solve=previous
