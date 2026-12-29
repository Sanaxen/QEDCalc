"""Exact generic-z principal-symbol rank for the concrete S-gap candidates.

For unit positive indices and nonpositive remaining indices, normalized
LP Mellin continuation represents numerator powers by derivatives at zero
inactive Schwinger parameters. Up to nonzero per-column signs/scalars the
leading large-exponent symbol of G**s is the product of (G_i/G)**n_i.
Ranks in the critical algebra and its nondegenerate off-boundary locus
are diagnostics; no complete period/IBP comparison or promotion claim.
"""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path
import sympy as sp
from examples import three_loop_stage5_vp05_s_generic_lp_audit as lp
from examples import three_loop_stage5_vp05_s_euler_audit as euler

EULER_NAME="report_1798586716554696700.json"
EULER_SHA="f0b9adc9262c81aa3ce3b80c71e19345677b68af9e2709e5212d68a1b03eef2a"
ROOT=Path("output/vp05_stage5_s_candidate_symbols")
STATUS="VP05_S_CANDIDATE_SYMBOL_RANK_NOT_RETENTION"
require=lp.require


def full_geometry():
    from three_loop.master_basis_api import _raw_specs_and_auxiliaries,_aux_name_to_momentum
    graph=dict(id="VP05",family="vp1_insert",external_vertex=3,open_vertices=5,
        photon_edges=[dict(label="k",a=1,b=4),dict(label="l",a=2,b=5)],insert_on="k")
    specs,_,aux=_raw_specs_and_auxiliaries(graph)
    names=sp.symbols("k l r p q")
    rows=tuple(tuple(v[str(k)] for k in names) for _,v in specs)
    require(rows==lp.PHYSICAL and tuple(m for m,_ in specs)==lp.MASSES,"Physical geometry")
    require(aux==["(k-l)^2","(l-r)^2","(r+p)^2","(r+q)^2"],"Auxiliary identity/order")
    auxrows=tuple(tuple(sp.sympify(_aux_name_to_momentum(n)).coeff(k) for k in names) for n in aux)
    return rows+auxrows,lp.MASSES+(False,)*4


def verify_canonical_geometry(props):
    """Compare ordered squared momenta, allowing only a whole-vector sign."""
    rows,masses=full_geometry()
    names=sp.symbols("k l r p q")
    require(len(props)==len(rows)==12,"Canonical twelve-line count")
    flips=[]
    for i,(prop,expected,massive) in enumerate(zip(props,rows,masses),1):
        require(prop.mass==("m2" if massive else "0"),f"Canonical line {i} mass")
        expr=sp.expand(sp.sympify(prop.momentum))
        actual=tuple(expr.coeff(k) for k in names)
        require(sp.expand(expr-sum(c*k for c,k in zip(actual,names)))==0,
                f"Canonical line {i} linear momentum")
        require(any(expected),f"Canonical line {i} zero momentum")
        neg=tuple(-c for c in expected)
        require(actual==expected or actual==neg,
                f"Canonical line {i} squared momentum: actual {actual}, expected +/-{expected}")
        if actual==neg:flips.append(i)
    return flips


def extended_polynomial(ids,x,z,geometry):
    vectors,masses=geometry
    L=sp.Matrix([vectors[i][:3] for i in ids]);E=sp.Matrix([vectors[i][3:] for i in ids])
    W=sp.diag(*x);A=L.T*W*L;B=L.T*W*E
    Q=sp.Matrix([[1,-z/2],[-z/2,z]])
    U=sp.expand(A.det())
    V=sp.expand(U*(sum(y for i,y in zip(ids,x) if masses[i])-sp.trace(E.T*W*E*Q))
        +sp.trace(B.T*A.adjugate()*B*Q))
    return U+V


def symbols(sec,keys):
    x,z,U,V=lp.polynomials(sec);G=U+V
    ids=tuple(i for i in range(12) if sec&(1<<i));t=sp.Symbol("t")
    require(len(keys)==lp.EXPECTED[sec] and len(set(keys))==len(keys),"Candidate count")
    require(all(len(k)==12 and all(k[i]==1 if i in ids else k[i]<=0 for i in range(12)) for k in keys),"Unit active indices")
    geometry=full_geometry();aux=sorted({i for k in keys for i in range(12) if k[i]<0})
    derivatives={}
    q=sp.Symbol("q0")
    for i in aux:
        ex=extended_polynomial(ids+(i,),x+(q,),z,geometry)
        require(sp.expand(ex.subs(q,0)-G)==0,"Extended G restriction")
        derivatives[i]=sp.expand(sp.diff(ex,q).subs(q,0))
    values=[sp.sympify(sp.prod((t*derivatives[i])**(-k[i]) for i in aux if k[i]<0)) for k in keys]
    return x,z,G,values


def curve_symbol_rank(keys):
    """Restriction to the proven nonisolated sec230 conic (diagnostic)."""
    x,z,G,values=symbols(230,keys)
    u,v,t=sp.symbols("u v t");field=sp.QQ.frac_field(z)
    curve=(1-z/4)*u*u+z*v*v/4+u/4-sp.Rational(3,64)
    sub=dict(zip(x,((u+v)/2,(u-v)/2,sp.Rational(3,16),-sp.Rational(3,8),-sp.Rational(3,8))))
    sub[t]=sp.Rational(4096,27)
    divisor=sp.Poly(curve,v,u,domain=field)
    rem=[sp.rem(sp.Poly(e.subs(sub,simultaneous=True),v,u,domain=field),divisor) for e in values]
    monomials=sorted({k for p in rem for k in p.monoms()})
    mat=sp.Matrix([[p.coeff_monomial(k) for p in rem] for k in monomials])
    return dict(candidates=[list(k) for k in keys],remainders=[str(p.as_expr()) for p in rem],
        rank=mat.rank(),candidate_count=len(keys),formal_independence_proven=False)


def build(sec,keys):
    x,z,G,values=symbols(sec,keys);t,b=sp.symbols("t b")
    variables=(b,t,*x)
    def integer(e):return lp.singular_integer_polynomial(e,variables,z)
    lines=["ring R=(0,z),("+",".join(map(str,variables))+"),dp;",
        "poly G="+integer(G)+";",
        "ideal I="+",".join("diff(G,"+str(y)+")" for y in x)+",t*G-1;",
        "ideal C="+",".join(integer(e) for e in values)+";",
        # Pivot by leading monomial; distinct LM guarantee linear independence
        # over coefficient field QQ(z), not over the polynomial ring.
        "proc vector_rank(ideal C, ideal B) {",
        " ideal P=0; int n=0; int i,j,m; poly p;",
        " for (i=1;i<=size(C);i++) {",
        "  p=reduce(C[i],B);",
        "  while (p!=0) {",
        "   m=0;",
        "   for (j=1;j<=n;j++) { if (leadmonom(p)==leadmonom(P[j])) { m=j; break; } }",
        "   if (m==0) { n=n+1; P[n]=p/leadcoef(p); break; }",
        "   p=p-leadcoef(p)*P[m];",
        "  }",
        " }",
        " return(n);",
        "}",
        'print("VP05_SYMBOL_START");',"option(redSB);",
        # b is a free dummy before localization. Remove it in this first
        # quotient so its dimension is the dimension of the prior critical ideal.
        "ideal J=I,b;","ideal B0=std(J);",
        'print("VP05_SYMBOL_SCHEME_DIM");',"print(dim(B0));",
        'print("VP05_SYMBOL_SCHEME_RANK");',"print(vector_rank(C,B0));",
        f"matrix H[{len(x)}][{len(x)}];"]
    for i,yi in enumerate(x,1):
        for j,yj in enumerate(x,1):
            lines.append(f"H[{i},{j}]=diff(diff(G,{yi}),{yj});")
    lines+=["poly D=det(H)*"+("*".join(map(str,x)))+";",
        'print("VP05_SYMBOL_REGULAR_START");',"ideal K=I,b*D-1;","ideal K0=std(K);",
        # Singular empty variety represented by unit ideal.
        'print("VP05_SYMBOL_REGULAR_DIM");',"print(dim(K0));",
        'print("VP05_SYMBOL_REGULAR_RANK");',"print(vector_rank(C,K0));",
        'print("VP05_LP_COMPLETE");',"quit;"]
    # G has integer coefficients already (physical Q halves cancel);
    # otherwise clearing G would change t=1/G in the symbol formula.
    require(sp.Poly(G,*x,z).domain==sp.ZZ,"Physical G coefficient ring")
    return "\n".join(lines)+"\n"


def parse(raw,n):
    lines=[x.strip() for x in raw.splitlines()]
    require(not any(x.startswith("?") for x in lines) and lines.count("VP05_LP_COMPLETE")==1,"Incomplete Singular calculation")
    def one(tag):
        items=[int(lines[i+1]) for i,x in enumerate(lines) if x==tag]
        require(len(items)==1,"Missing or duplicate "+tag)
        return items[0]
    d=one("VP05_SYMBOL_SCHEME_DIM");r=one("VP05_SYMBOL_SCHEME_RANK")
    q=one("VP05_SYMBOL_REGULAR_DIM");s=one("VP05_SYMBOL_REGULAR_RANK")
    require(d>=0 and -1<=q<=0 and 0<=s<=r<=n,"Invalid dimensions or ranks")
    require(q!=-1 or s==0,"Empty regular locus")
    return dict(scheme_dimension=d,scheme_rank=r,regular_dimension=q,regular_rank=s,
        full_scheme_rank=r==n,full_regular_rank=s==n)


def main():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop.master_basis_api import build_family_spec
    ap=argparse.ArgumentParser()
    ap.add_argument("--sector",type=int,choices=sorted(lp.EXPECTED))
    ap.add_argument("--seconds",type=int,default=420)
    args=ap.parse_args();require(1<=args.seconds<=43200,"Time budget")
    source=link.load_pin(euler.ROOT/EULER_NAME,EULER_SHA)
    require(source["status"]==euler.STATUS and source["combined_structural_matches"]==14
        and source["sector230"]==euler.exact_euler() and source["formal_s_retention"]==0,"Euler evidence")
    manifest=link.load_pin(link.MANIFEST,link.MANIFEST_SHA);masters=link.keys(manifest["candidate_masters"])
    require(len(masters)==63 and {s:sum(link.sector(k)==s for k in masters) for s in lp.EXPECTED}==lp.EXPECTED,"Manifest membership")
    # Squared momenta are unchanged by the Kira whole-vector sign convention.
    props=build_family_spec("VP05_full").propagators
    flips=verify_canonical_geometry(props)
    print("VP05_SYMBOL_CANONICAL_GEOMETRY",json.dumps(dict(verified_lines=12,sign_flipped_lines=flips)),flush=True)
    w.j.check_host();no_wsl_solver_or_guard();ROOT.mkdir(exist_ok=True)
    curve=curve_symbol_rank(sorted(k for k in masters if link.sector(k)==230))
    print("VP05_SYMBOL_230_CURVE",json.dumps(curve),flush=True)
    records=[];start=time.monotonic()
    sectors=[args.sector] if args.sector else sorted(lp.EXPECTED,key=lambda s:(s.bit_count(),s))
    for sec in sectors:
        w.j.check_host()
        keys=sorted(k for k in masters if link.sector(k)==sec);code=build(sec,keys)
        fp=hashlib.sha256(code.encode()).hexdigest()
        script=lp.ROOT/f"sector{sec}_symbols_{fp}.sing"
        if not script.exists():
            with script.open("x",encoding="utf-8",newline="\n") as f:f.write(code)
        require(lp.sha(script)==fp,"Script pin")
        checkpoint=ROOT/f"sector{sec}_{fp}_complete.json"
        if checkpoint.exists():
            rec=json.loads(checkpoint.read_text(encoding="utf-8"));log=Path(rec["log"])
            require(log.resolve().parent==lp.ROOT.resolve() and lp.sha(log)==rec["log_sha256"]
                and rec["sector"]==sec and rec["script_sha256"]==fp
                and rec["candidates"]==[list(k) for k in keys],"Saved checkpoint scope")
            require(rec["complete"] and all(rec[k]==v for k,v in parse(log.read_text(encoding="utf-8"),len(keys)).items()),"Saved rank")
            records.append(rec);print("VP05_SYMBOL_REUSE",json.dumps(rec),flush=True);continue
        log=lp.ROOT/f"sector{sec}_symbols_{fp}_{time.time_ns()}.log"
        print("VP05_SYMBOL_RUN",sec,len(keys),flush=True)
        result=subprocess.run(["wsl.exe","--exec","bash","-c",
            "set -o pipefail; tr -d '\\r' < examples/run_vp05_s_generic_lp_guard.sh | bash -s -- \"$1\" \"$2\" \"$3\"",
            "vp05",script.as_posix(),log.as_posix(),str(args.seconds)])
        rec=dict(sector=sec,script_sha256=fp,candidates=[list(k) for k in keys],candidate_count=len(keys),
            log=str(log),returncode=result.returncode,complete=False)
        if log.is_file():rec["log_sha256"]=lp.sha(log)
        if result.returncode==0:
            try:
                rec.update(parse(log.read_text(encoding="utf-8"),len(keys)));rec["complete"]=True
                with checkpoint.open("x",encoding="utf-8") as f:json.dump(rec,f,indent=2)
            except (RuntimeError,ValueError,OSError) as e:rec["issue"]=str(e)
        records.append(rec);print("VP05_SYMBOL_RESULT",json.dumps(rec),flush=True)
        if result.returncode in (126,130):break
    dest=ROOT/f"report_{time.time_ns()}.json"
    with dest.open("x",encoding="utf-8") as f:json.dump(dict(status=STATUS,records=records,planned=len(sectors),
        completed=sum(r["complete"] for r in records),full_scheme_rank=sum(r.get("full_scheme_rank",False) for r in records),
        full_regular_rank=sum(r.get("full_regular_rank",False) for r in records),euler_sha256=EULER_SHA,sector230_curve_symbols=curve,canonical_sign_flipped_lines=flips,
        concrete_candidate_independence_proven=False,formal_s_retention=0,full_closure_proven=False,promotion_ready=False),f,indent=2)
    print(STATUS,str(dest),time.monotonic()-start,flush=True)


if __name__=="__main__":main()
