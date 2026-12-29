"""Generic characteristic-zero LP critical quotient dimensions for the 14 S gaps.

Independent structural count, not proof of concrete candidate independence
or full seed-cone retention. Isolated Singular jobs are checkpointed by
completed sector, and never modify any original Kira or proof files.
"""
import argparse
import hashlib
import itertools
import json
import subprocess
import time
from pathlib import Path
import sympy as sp

ANCESTRY_SHA="7c85a69dcc8133ebd5123af69c8c51b80645130770b5571529eafe7450a09fa9"
ANCESTRY_NAME="report_1798584888724075900.json"
EXPECTED={202:3,203:4,204:1,205:1,206:1,207:4,228:2,229:6,230:3,231:5,234:2,237:5,238:5,239:4}
STATUS="VP05_S_GENERIC_LP_COUNTS_NOT_RETENTION"
ROOT=Path("output/vp05_stage5_s_generic_lp_audit")
PHYSICAL=((-1,0,0,1,1),(-1,-1,0,1,1),(-1,-1,0,1,0),(0,-1,0,1,0),
          (1,0,0,0,0),(0,1,0,0,0),(0,0,1,0,0),(1,0,1,0,0))
MASSES=(True,True,True,True,False,False,True,True)

def require(ok,msg):
    if not ok:raise RuntimeError(msg)

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def polynomials(sec):
    from three_loop.vp1_family_autodiscovery import _vp1_denominator_specs
    graph=dict(id="VP05",family="vp1_insert",external_vertex=3,open_vertices=5,
               photon_edges=[dict(label="k",a=1,b=4),dict(label="l",a=2,b=5)],insert_on="k")
    spec=_vp1_denominator_specs(graph)
    require(tuple(tuple(v[k] for k in ("k","l","r","p","q")) for _,v in spec)==PHYSICAL
        and tuple(m for m,v in spec)==MASSES,"Physical denominator identity")
    require(sec in EXPECTED,"Gap sector")
    ids=[i for i in range(8) if sec&(1<<i)]
    x=tuple(sp.Symbol("x"+str(i+1)) for i in ids);z=sp.Symbol("z")
    L=sp.Matrix([PHYSICAL[i][:3] for i in ids]);E=sp.Matrix([PHYSICAL[i][3:] for i in ids])
    W=sp.diag(*x);A=L.T*W*L;B=L.T*W*E;Q=sp.Matrix([[1,-z/2],[-z/2,z]])
    U=sp.expand(A.det())
    V=sp.expand(U*(sum(y for y,i in zip(x,ids) if MASSES[i])-sp.trace(E.T*W*E*Q))
        +sp.trace(B.T*A.adjugate()*B*Q))
    require(U!=0,"Rank-deficient physical sector")
    return x,z,U,V

def symmetries(x,z,G):
    terms=dict(sp.Poly(G,*x,z).terms());n=len(x)
    # Exact unspecialized parameter permutations, not numerical coincidences.
    return [p for p in itertools.permutations(range(n))
        if {tuple(k[i] for i in p)+(k[-1],):c for k,c in terms.items()}==terms]

def singular_integer_polynomial(e,variables,z):
    """Clear only nonzero rational constants; equivalent ideal over QQ(z).

    Singular can parse an unparenthesized power followed by / as a
    rational exponent. Sending integer-coefficient polynomials avoids it.
    """
    den,p=sp.Poly(e,*variables,z,domain=sp.QQ).clear_denoms(convert=True)
    require(den!=0 and p.domain==sp.ZZ,"Integer polynomial")
    return str(p.as_expr()).replace("**","^")


def sector230_critical_curve():
    """Exact obstruction to a finite critical quotient, not a master count."""
    x,z,U,V=polynomials(230);G=U+V
    u,v=sp.symbols("u v");field=sp.QQ.frac_field(z)
    curve=(1-z/4)*u*u+z*v*v/4+u/4-sp.Rational(3,64)
    values=((u+v)/2,(u-v)/2,sp.Rational(3,16),-sp.Rational(3,8),-sp.Rational(3,8))
    sub=dict(zip(x,values));critical_value=sp.Rational(27,4096)
    divisor=sp.Poly(curve,v,u,domain=field)
    require(divisor.total_degree()==2 and divisor.degree(v)==2,"Nonconstant curve")
    residuals=[sp.diff(G,y) for y in x]+[G-critical_value]
    require(all(sp.rem(sp.Poly(e.subs(sub,simultaneous=True),v,u,domain=field),divisor).is_zero
        for e in residuals),"Sector230 critical curve residual")
    return dict(sector=230,field="QQ(z)",curve=str(curve),coordinate_map=dict(zip(map(str,x),map(str,values))),
        t=str(1/critical_value),critical_value=str(critical_value),exact_zero_remainders=len(residuals),
        positive_dimensional=True,isolated_quotient_count_applicable=False)


def build_script(sec):
    x,z,U,V=polynomials(sec);G=U+V;perms=symmetries(x,z,G);n=len(x)
    t=sp.Symbol("t")
    # Optimize the ubiquitous single-transposition group by contracting
    # the gradient ideal to its even invariant subring (characteristic 0).
    if len(perms)==2:
        p=perms[1];sw=[i for i,j in enumerate(p) if i!=j]
        if len(sw)==2 and p[sw[0]]==sw[1] and p[sw[1]]==sw[0]:
            a,b=(x[i] for i in sw);u,v,h=sp.symbols("u v h")
            centered=sp.Poly(sp.expand(G.subs({a:(u+h)/2,b:(u-h)/2},simultaneous=True)),h)
            require(all(k[0]%2==0 for k,c in centered.terms()),"Parity")
            g=sp.expand(sum(c*v**(k[0]//2) for k,c in centered.terms()))
            require(sp.expand(g.subs(v,h*h)-centered.as_expr())==0,"Invariant contraction")
            variables=(t,*[y for y in x if y not in (a,b)],u,v)
            eqs=[sp.diff(g,y) for y in variables[1:-1]]+[v*sp.diff(g,v),t*g-1]
            lines=["ring R=(0,z),("+",".join(map(str,variables))+"),dp;",
                "ideal I="+",".join(singular_integer_polynomial(e,variables,z) for e in eqs)+";",
                'print("VP05_LP_START");',"option(redSB);","ideal B=std(I);",
                'print("VP05_LP_DIM");',"print(dim(B));",
                'if (dim(B)!=0) { print("VP05_LP_INVALID_DIM"); quit; }',
                'print("VP05_LP_INVARIANT_DIM");',"print(vdim(B));",
                'print("VP05_LP_EVEN_CONTRACTION");',"print(1);",
                'print("VP05_LP_COMPLETE");',"quit;"]
            return "\n".join(lines)+"\n",len(perms),"even_gradient_contraction"
    variables=(t,*x)
    lines=["ring R=(0,z),("+",".join(map(str,variables))+"),dp;",
        "poly G="+str(sp.expand(G)).replace("**","^")+";",
        "ideal I="+",".join("diff(G,"+str(y)+")" for y in x)+",t*G-1;",
        'print("VP05_LP_START");',"option(redSB);","ideal B=std(I);",
        'print("VP05_LP_DIM");',"print(dim(B));",
        'if (dim(B)!=0) { print("VP05_LP_INVALID_DIM"); quit; }',
        'print("VP05_LP_QUOTIENT_DIM");',"print(vdim(B));",
        "ideal K=kbase(B);","int n=size(K);","matrix A[n][n];","int i,j;",
        "poly remp,tmp,mon;","number total=0;","number tr;"]
    for index,p in enumerate(perms):
        # Coordinate map uses the inverse convention of the monomial permutation
        # test, but enumerating the entire group gives the same Reynolds sum.
        lines+=["map phi=R,t,"+",".join(str(x[j]) for j in p)+";","tr=0;",
            "for (i=1;i<=n;i++) {"," mon=K[i];"," remp=reduce(phi(mon),B);",
            " for (j=1;j<=n;j++) {"," tmp=remp;"," while (tmp!=0) {",
            "  if (leadmonom(tmp)==K[j]) { A[j,i]=A[j,i]+leadcoef(tmp); if (i==j) { tr=tr+leadcoef(tmp); } }",
            "  tmp=tmp-lead(tmp);"," }"," }","}",
            'print("VP05_LP_TRACE");',"print(tr);","total=total+tr;","kill phi;"]
        if index==0:lines+=['if (tr!=n) { print("VP05_LP_INVALID_IDENTITY_TRACE"); quit; }']
    g=len(perms)
    lines+=['print("VP05_LP_INVARIANT_DIM");',f"print(total/{g});",
        f"matrix C=A*A-{g}*A;","int bad=0;",
        "for (i=1;i<=n;i++) { for (j=1;j<=n;j++) { if (C[i,j]!=0) { bad=bad+1; } } }",
        'print("VP05_LP_PROJECTOR_NONZERO");',"print(bad);",
        'if (bad!=0) { print("VP05_LP_INVALID_PROJECTOR"); quit; }',
        'print("VP05_LP_COMPLETE");',"quit;"]
    return "\n".join(lines)+"\n",g,"reynolds_projector"

def parse_log(text,method,group):
    lines=[x.strip() for x in text.splitlines()]
    require(not any(x.startswith("?") or "VP05_LP_INVALID" in x for x in lines),"Singular error")
    require(lines.count("VP05_LP_COMPLETE")==1,"Incomplete quotient")
    def values(marker):
        return [int(lines[i+1]) for i,x in enumerate(lines) if x==marker]
    require(values("VP05_LP_DIM")==[0],"Critical ideal dimension")
    if method=="even_gradient_contraction":require(values("VP05_LP_EVEN_CONTRACTION")==[1],"Contraction marker")
    else:require(values("VP05_LP_PROJECTOR_NONZERO")==[0],"Projector defect")
    dims=values("VP05_LP_INVARIANT_DIM");require(len(dims)==1 and dims[0]>0,"Invariant dimension")
    result=dict(invariant_dimension=dims[0])
    if method=="reynolds_projector":
        q=values("VP05_LP_QUOTIENT_DIM");tr=values("VP05_LP_TRACE")
        require(len(q)==1 and len(tr)==group and tr[0]==q[0] and sum(tr)==group*dims[0],"Trace consistency")
        require(dims[0]<=q[0],"Invariant dimension exceeds quotient")
        result.update(quotient_dimension=q[0],traces=tr)
    return result

def main():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    ap=argparse.ArgumentParser()
    ap.add_argument("--sector",type=int,choices=sorted(EXPECTED))
    ap.add_argument("--seconds",type=int,default=1800)
    args=ap.parse_args();require(1<=args.seconds<=43200,"Time budget")
    ancestry=link.load_pin(link.ROOT/"vp05_stage5_global_closure_ancestry"/ANCESTRY_NAME,ANCESTRY_SHA)
    require(ancestry["historical_union_refinement_chain_consistent"] and ancestry["candidate_count"]==63
        and ancestry["formal_s_retention"]==0,"Ancestry scope")
    manifest=link.load_pin(link.MANIFEST,link.MANIFEST_SHA);masters=link.keys(manifest["candidate_masters"])
    require(len(masters)==63 and {s:sum(link.sector(k)==s for k in masters) for s in EXPECTED}==EXPECTED,"Master membership")
    w.b.r.check_pins(ancestry["evidence"]);w.j.check_host();no_wsl_solver_or_guard()
    ROOT.mkdir(exist_ok=True)
    records=[];start=time.monotonic()
    obstruction=sector230_critical_curve()
    print("VP05_S_LP_230_CRITICAL_CURVE",json.dumps(obstruction),flush=True)
    # Small/factorized sectors first; retain every successful generic result.
    sectors=[args.sector] if args.sector else sorted(EXPECTED,key=lambda s:(s.bit_count(),s))
    for sec in sectors:
        w.j.check_host()
        code,group,method=build_script(sec)
        fp=hashlib.sha256(code.encode()).hexdigest()
        script=ROOT/f"sector{sec}_{fp}.sing"
        if not script.exists():
            with script.open("x",encoding="utf-8",newline="\n") as f:f.write(code)
        require(sha(script)==fp,"Script mismatch")
        checkpoint=ROOT/f"sector{sec}_{fp}_complete.json"
        if checkpoint.exists():
            rec=json.loads(checkpoint.read_text(encoding="utf-8"))
            log=Path(rec["log"]);require(log.resolve().parent==ROOT.resolve() and sha(log)==rec["log_sha256"],"Saved log pin")
            require(rec["sector"]==sec and rec["script_sha256"]==fp and rec["method"]==method and rec["symmetry_order"]==group
                and rec["candidate_count"]==EXPECTED[sec],"Saved checkpoint scope")
            require(parse_log(log.read_text(encoding="utf-8"),method,group)["invariant_dimension"]==rec["invariant_dimension"],"Saved dimension")
            records.append(rec);print("VP05_S_GENERIC_LP_REUSE",json.dumps(rec),flush=True);continue
        log=ROOT/f"sector{sec}_{fp}_{time.time_ns()}.log"
        print("VP05_S_GENERIC_LP_START",sec,group,method,flush=True)
        result=subprocess.run(["wsl.exe","--exec","bash","-c",
            "set -o pipefail; tr -d '\\r' < examples/run_vp05_s_generic_lp_guard.sh | bash -s -- \"$1\" \"$2\" \"$3\"",
            "vp05",script.as_posix(),log.as_posix(),str(args.seconds)])
        rec=dict(sector=sec,script_sha256=fp,method=method,symmetry_order=group,candidate_count=EXPECTED[sec],
            log=str(log),returncode=result.returncode,complete=False)
        if log.is_file():rec["log_sha256"]=sha(log)
        if result.returncode==0:
            try:
                rec.update(parse_log(log.read_text(encoding="utf-8"),method,group))
                rec.update(complete=True,count_matches=rec["invariant_dimension"]==EXPECTED[sec])
                with checkpoint.open("x",encoding="utf-8") as f:json.dump(rec,f,indent=2)
            except (RuntimeError,ValueError,OSError) as e:rec["issue"]=str(e)
        records.append(rec)
        print("VP05_S_GENERIC_LP_RESULT",json.dumps(rec),flush=True)
        if result.returncode in (126,130):break
    w.b.r.check_pins(ancestry["evidence"])
    path=ROOT/f"report_{time.time_ns()}.json"
    with path.open("x",encoding="utf-8") as f:json.dump(dict(status=STATUS,records=records,
        completed=sum(x["complete"] for x in records),matched=sum(x.get("count_matches",False) for x in records),
        planned=len(sectors),sector230_critical_curve=obstruction,formal_s_retention=0,concrete_candidate_independence_proven=False,
        full_closure_proven=False,promotion_ready=False,ancestry_sha256=ANCESTRY_SHA),f,indent=2)
    print(STATUS,str(path),time.monotonic()-start,flush=True)

if __name__=="__main__":main()
