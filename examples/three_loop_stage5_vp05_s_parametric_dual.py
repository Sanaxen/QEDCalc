"""VP05 exact sector-local formal parametric dual witnesses.

No standard seed receipt, no proof of absence of relations induced from
strict supersectors. Formal stationary-phase argument and the IBP mapping
are documented in doc/THREE_LOOP_WORKLOG.md. This program checks their
algebraic hypotheses, including the actual Morse-Bott period for sec230.
"""
import hashlib
import json
import time
from pathlib import Path
import sympy as sp
from examples import three_loop_stage5_vp05_s_symbol_localization as loc

sym=loc.sym
lp=sym.lp
require=lp.require
SOURCE="report_1798590410963964100.json"
SHA="c53182e074e93bc054d09d7f39c5431f203e69fe46d0001171af133f03e94ae5"
ROOT=Path("output/vp05_stage5_s_parametric_dual")
STATUS="VP05_S_SECTOR_LOCAL_PARAMETRIC_DUAL_NOT_RETENTION"


def zero_matrix(a):
    return all(sp.expand(e)==0 for e in a)


def ibp_geometry():
    """Verify all15 loop derivative field transformations in Euclidean conventions.

    D_i=(L_i*l+E_i*p)^2 + mass_i, external Gram Qe=-Q.
    Wick-continuation convention is consistent with the existing LP G.
    """
    rows,masses=sym.full_geometry();z=sp.Symbol("z")
    qe=sp.Matrix([[-1,z/2],[z/2,-z]])
    n=12;x=sp.symbols("x1:13");q=sp.symbols("q1:13")
    S=sp.zeros(5);idx=[(i,j) for i in range(3) for j in range(i,5)]
    for a,(i,j) in zip(q,idx):S[i,j]=S[j,i]=a
    S[3:5,3:5]=qe
    vectors=[sp.Matrix(1,5,row) for row in rows]
    D=sp.Matrix([(v*S*v.T)[0]+int(m) for v,m in zip(vectors,masses)])
    D=D.applyfunc(sp.expand);M=D.jacobian(q);det=M.det()
    require(det!=0 and len(q)==n,"Independent denominator coordinates")
    Mi=M.inv();offset=D.subs(dict.fromkeys(q,0));X=sp.Matrix(x)
    L=sp.Matrix([r[:3] for r in rows]);E=sp.Matrix([r[3:] for r in rows])
    W=sp.diag(*x);A=L.T*W*L;B=L.T*W*E
    C=sum(a*int(m) for a,m in zip(x,masses))+sp.trace(E.T*W*E*qe)
    checks=[]
    for a in range(3):
        for b in range(5):
            T=sp.zeros(5);T[a,b]=1
            Sdot=T*S+S*T.T
            dD=sp.Matrix([(v*Sdot*v.T)[0] for v in vectors]).applyfunc(sp.expand)
            coeff=dD.jacobian(q)*Mi;const=dD.subs(dict.fromkeys(q,0))-coeff*offset
            require(zero_matrix(dD-coeff*D-const),"Exact affine IBP direction")
            V=coeff.T*X;Vw=sp.diag(*V);c0=(X.T*const)[0]
            Tll=T[:3,:3];R=T[:3,3:5]
            dA=L.T*Vw*L;dB=L.T*Vw*E
            dC=sum(a*int(m) for a,m in zip(V,masses))+sp.trace(E.T*Vw*E*qe)+c0
            require(zero_matrix(dA-Tll.T*A-A*Tll),"Schwinger A variation")
            require(zero_matrix(dB-Tll.T*B-A*R),"Schwinger B variation")
            require(sp.expand(dC-sp.trace((R.T*B+B.T*R)*qe))==0,"Schwinger C variation")
            checks.append(dict(loop=a+1,direction=b+1,trace=int(sp.trace(Tll)),
                affine_denominator_identity=True,schwinger_matrix_identities=True))
    return dict(denominator_coordinate_determinant=str(det),directions=checks,
                exact_directions=len(checks),matrix_variation_verified=True)


def sector230_period(keys):
    """Two simple saddles and a genuine conic residue row, over QQ(z)."""
    x,z,G,values=sym.symbols(230,keys)
    u,v,w,h,c,H,t=sp.symbols("u v w h c H t")
    alpha=1-z/4;p=(w*w-h*h)/4
    Gnormal=c*(w*H+p*(w+1))+p*H
    H0=alpha*u*u+z*v*v/4+(w+1)*u
    coords=dict(zip(x,((u+v)/2,(u-v)/2,c,(w+h)/2,(w-h)/2)))
    g=sp.expand(Gnormal.subs(H,H0))
    require(sp.expand(G.subs(coords,simultaneous=True)-g)==0,"Original LP identity")
    pos={H:sp.Rational(3,64),w:-sp.Rational(3,4),h:0,c:sp.Rational(3,16)}
    normal=(H,w,h,c);g0=Gnormal.subs(pos)
    require(g0==sp.Rational(27,4096) and all(sp.diff(Gnormal,y).subs(pos)==0 for y in normal),"Normal critical point")
    normal_det=sp.hessian(Gnormal,normal).subs(pos).det()
    require(normal_det!=0,"Nondegenerate transverse Hessian")
    jac=sp.Matrix(list(coords.values())).jacobian((u,v,w,h,c)).det()
    require(jac!=0 and sp.diff(H0,v)==z*v/2,"Coordinate Jacobian")
    # At fixed H, dx is a nonzero constant times du/v times the normal volume.
    # Center the conic in u. At infinity v ~ k*u', k^2=-4*alpha/z.
    # The coefficient of du'/u' in u*du'/v is center/k; that in v*du'/v is zero.
    center=-1/(8*alpha)
    curve=sp.expand(H0.subs(w,pos[w])-pos[H])
    a=sp.Symbol("a")
    centered=sp.expand(curve.subs(u,a+center))
    require(sp.cancel(sp.expand(centered).coeff(a,1))==0 and sp.Poly(centered,v,a).degree(v)==2,"Centered smooth conic")
    require(sp.cancel(centered.subs({a:0,v:0}))!=0,"Nondegenerate conic")
    rem=sym.curve_symbol_rank(keys)["remainders"]
    require(len(rem)==3,"Three curve symbols")
    residues=[]
    for r in rem:
        expr=sp.sympify(r,locals={"u":u,"v":v,"z":z})
        require(sp.Poly(expr,u,v).total_degree()<=1,"Linear conic symbol")
        residues.append(sp.cancel(expr.subs({u:center,v:0})))
    require(residues==[-sp.Rational(16,3),-sp.Rational(32,3),1],"Actual conic residue row")
    records=[];rows=[]
    for j in (1,2):
        if j==1:
            ww=-sp.Rational(1,4);uu=3/(2*z-8);hh2=(z-16)/(16*z-64);cc=-3/(4*z-16);f=h*h-hh2
        else:
            ww=-4/z;uu=2/z;cc=2*(8-z)/z**2;f=h
        sub={u:uu,v:0,w:ww,c:cc};field=sp.QQ.frac_field(z);div=sp.Poly(f,h,domain=field)
        def red(e):
            return sp.factor(sp.rem(sp.Poly(sp.cancel(e.subs(sub)),h,domain=field),div).as_expr())
        require(all(red(sp.diff(g,y))==0 for y in (u,v,w,h,c)),"Regular gradient")
        gg=red(g);det=red(sp.hessian(g,(u,v,w,h,c)).applyfunc(red).det())
        product=red(((u*u-v*v)/4)*c*((w*w-h*h)/4))
        require(gg!=0 and det!=0 and product!=0 and not (gg.has(h) or det.has(h) or product.has(h)),"Regular proper off-boundary point")
        row=[red(e.subs(coords,simultaneous=True).subs(t,1/gg)) for e in values]
        require(not any(e.has(h) for e in row),"Branch-independent symbol row")
        rows.append(row)
        records.append(dict(equations={str(k):str(s) for k,s in sub.items()},h_equation=str(f),
            critical_value=str(gg),hessian_determinant=str(det),active_coordinate_product=str(product),symbols=list(map(str,row))))
    rows.append(residues);det=sp.factor(sp.Matrix(rows).det())
    require(det!=0,"Actual formal period matrix determinant")
    return dict(sector=230,candidate_count=3,normal_hessian_determinant=str(normal_det),
        volume_jacobian=str(jac),centered_conic=str(sp.factor(centered)),residue_row=list(map(str,residues)),
        regular_points=records,matrix=[list(map(str,r)) for r in rows],determinant=str(det),
        formal_dual_rank=3)


def audit_localization(source,prior,check_files=True):
    require(source["status"]==loc.STATUS and source["source_sha256"]==loc.SHA
        and source["prior_scheme_matches"]==14 and source["prior_scheme_candidate_count"]==46
        and source["completed"]==source["planned"]==5 and source["formal_s_retention"]==0,"Localization report scope")
    records=source["records"]
    require(len(records)==5 and {a["sector"] for a in records}==set(loc.SECTORS),"Localization sector scope")
    result=[]
    for a in records:
        sec=a["sector"];n=lp.EXPECTED[sec];keys=list(map(tuple,prior[sec]["candidates"]))
        code=loc.build_230(keys) if sec==230 else loc.build_finite(sec,keys)
        fp=hashlib.sha256(code.encode()).hexdigest()
        require(a["complete"] and a["returncode"]==0 and a["candidate_count"]==n and a["script_sha256"]==fp,"Localization pin scope")
        if check_files:
            script=lp.ROOT/f"sector{sec}_loc_{fp}.sing";log=Path(a["log"])
            require(log.resolve().parent==lp.ROOT.resolve() and lp.sha(log)==a["log_sha256"] and lp.sha(script)==fp,"Original localization pins")
            require(all(a[k]==v for k,v in loc.parse(log.read_text(encoding="utf-8"),sec,n).items()),"Original localization parsed evidence")
        if sec==230:
            require(a["union_curve_and_regular_rank"]==3 and a["curve_kernel_nonzero"],"Prior sec230 diagnostic")
        else:
            require(a["hessian_length"]==a["algebra_length"] and a["hessian_rank"]==n,"All critical points nondegenerate and rank full")
            result.append(dict(sector=sec,rank=n,boundary_rank=a["both_rank"],critical_locus="isolated_nondegenerate"))
    for sec,r in prior.items():
        if sec in loc.SECTORS:continue
        n=lp.EXPECTED[sec]
        require(r["full_regular_rank"] and r["regular_rank"]==n,"Prior regular rank")
        result.append(dict(sector=sec,rank=n,boundary_rank=n,critical_locus="isolated_nondegenerate_subset"))
    require(len(result)==13 and sum(r["rank"] for r in result)==43,"13 sector formal rank scope")
    return sorted(result,key=lambda r:r["sector"])


def main():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    p=link.load_pin(sym.ROOT/loc.SOURCE,loc.SHA);by=loc.audit_source(p)
    source=link.load_pin(loc.ROOT/SOURCE,SHA);ranks=audit_localization(source,by)
    manifest=link.load_pin(link.MANIFEST,link.MANIFEST_SHA);masters=link.keys(manifest["candidate_masters"])
    require(len(masters)==63 and all(set(map(tuple,r["candidates"]))=={k for k in masters if link.sector(k)==sec}
        for sec,r in by.items()),"Manifest membership")
    geom=ibp_geometry();period=sector230_period(list(map(tuple,by[230]["candidates"])))
    data=dict(status=STATUS,source_sha256=SHA,ibp_geometry=geom,isolated_ranks=ranks,sector230=period,
        formal_sector_local_dual_rank=46,sector_local_ibp_compatibility_verified=True,
        global_independence_proven=False,supersector_induced_relations_excluded=False,
        additional_symmetry_relations_excluded=False,sector_local_momentum_ibp_only=True,
        formal_s_retention=0,full_closure_proven=False,promotion_ready=False)
    ROOT.mkdir(exist_ok=True);dest=ROOT/f"report_{time.time_ns()}.json"
    with dest.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2)
    print(STATUS,json.dumps(data),str(dest),flush=True)


if __name__=="__main__":main()
