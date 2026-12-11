"""Read-only checkpoint reuse and exact Fermat input export; no promotion."""
import json,runpy,time,hashlib
from examples import three_loop_stage5_vp05_203_linear_joint as joint
from examples import three_loop_stage5_vp05_203_quadratic_external as original
sp=joint.sp
def export(rows,masters):
    if len(rows)!=123: return previous(rows,masters)
    unknown=sorted(set().union(*(set(r) for r in rows))-masters)
    known=sorted(set().union(*(set(r) for r in rows))&masters)
    cols=unknown+known
    if len(cols)!=77: raise RuntimeError("Unexpected matrix scope")
    symbols=sorted(set().union(*(c.free_symbols for r in rows for c in map(sp.sympify,r.values()))),key=str)
    names={s:sp.Symbol("v"+str(i+1)) for i,s in enumerate(symbols)}
    def expr(c):
        c=sp.cancel(c)
        n,d=sp.fraction(c)
        for x in (n,d):
            if symbols: sp.Poly(x,*symbols,domain=sp.QQ)
            elif not x.is_Rational: raise ValueError("Nonrational coefficient")
        return str(c.xreplace(names)).replace("**","^")
    lines=["&(J="+str(v)+");" for v in names.values()]
    lines.append("Array m["+str(len(rows))+","+str(len(cols))+"];")
    for i,r in enumerate(rows,1):
        for k,c in sorted(r.items()):
            lines.append("m["+str(i)+","+str(cols.index(k)+1)+"]:=("+expr(c)+");")
    lines.extend(["Rowreduce(m);","!m;","&q;"])
    root=original.ROOT.parent/"vp05_stage5_203_fermat"
    root.mkdir(exist_ok=True)
    path=root/("matrix_"+str(time.time_ns())+".frm")
    path.write_text("\n".join(lines)+"\n",encoding="ascii")
    payload={"status":"FERMAT_INPUT_ONLY_NOT_PROOF","matrix":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"unknowns":unknown,"knowns":known,"symbols":{str(v):str(s) for s,v in names.items()},"equations":[joint.p.encode(r) for r in rows],"production_inserted":False}
    receipt=path.with_suffix(".json")
    receipt.write_text(json.dumps(payload,indent=2),encoding="utf-8")
    print("VP05_FERMAT_EXPORT_REPORT",receipt,flush=True)
    raise SystemExit(0)
previous=joint.solve
if __name__=="__main__":
    joint.solve=export
    try:
        # Do not change original source or checkpoint fingerprints.
        runpy.run_module(original.__name__,run_name="__main__",alter_sys=True)
    finally:
        joint.solve=previous
