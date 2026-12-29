"""Independent sec230 equivariant Euler index; not a retention certificate.

Compute compactly supported Euler characteristics of four fixed-locus
complements by linear-fiber elimination and double-cover stratification.
The determinant-twisted Euler index is NOT assumed to be the dimension
of a concrete master basis: twisted cohomology concentration and the
integer-index top-sector comparison require separate justification.
"""
import hashlib
import json
import time
from pathlib import Path
import sympy as sp
from examples import three_loop_stage5_vp05_s_generic_lp_audit as lp

REPORT_NAME="report_1798585917870450700.json"
REPORT_SHA="e20516aae85364e7085210e2ba0e610036e5aca75cbcca4f6da5dd978c3e87ca"
ROOT=Path("output/vp05_stage5_s_euler_audit")
STATUS="VP05_S_EQUIVARIANT_EULER_INDEX_NOT_RETENTION"
require=lp.require


def exact_euler():
    x,z,U,V=lp.polynomials(230)
    group=lp.symmetries(x,z,U+V)
    require(group==[(0,1,2,3,4),(0,1,2,4,3),(1,0,2,3,4),(1,0,2,4,3)],"Two independent swaps")
    u,v,w,h,c,p,H=sp.symbols("u v w h c p H")
    alpha=1-z/4
    H0=alpha*u*u+z*v*v/4+(w+1)*u
    p0=(w*w-h*h)/4
    A=w*H+p*(w+1);B=p*H
    coords=dict(zip(x,[(u+v)/2,(u-v)/2,c,(w+h)/2,(w-h)/2]))
    require(sp.expand((U+V).subs(coords,simultaneous=True)-(c*A+B).subs({H:H0,p:p0}))==0,"LP linear-fiber identity")
    # A != 0: complement fiber C* (Euler zero).
    # A == 0, B != 0: fiber C (Euler one).
    # H,p != 0 implies w != 0,-1, H=-p(w+1)/w.
    solution=-p*(w+1)/w
    require(sp.cancel(A.subs(H,solution))==0 and A.subs(w,0)==p and A.subs(w,-1)==-H,"A=0 elimination")
    # Base (u,w,p): u in C, w in C minus {0,-1}, p in C*.
    # v^2 = f, h^2 = g. Branches v=0, h=0.
    f=sp.cancel(4*(solution-alpha*u*u-(w+1)*u)/z)
    g=w*w-4*p
    pv=-w*u*(alpha*u+w+1)/(w+1)
    ph=w*w/4
    require(sp.cancel(f.subs(p,pv))==0 and sp.expand(g.subs(p,ph))==0,"Branch solutions")
    require(sp.cancel(sp.diff(f,p))==-4*(w+1)/(z*w),"Linear branch coefficient")
    require(sp.expand(sp.diff(g,p))==-4,"Other branch coefficient")
    # v=0: u != 0,-(w+1)/alpha, distinct for generic z != 0,4.
    # h=0: exactly one permitted p, arbitrary u.
    # intersection: alpha*u^2+(w+1)*u+w(w+1)/4=0.
    q=alpha*u*u+(w+1)*u+w*(w+1)/4
    require(sp.cancel(f.subs(p,ph)+4*q/z)==0,"Branch intersection equation")
    disc=sp.factor(sp.discriminant(q,u))
    require(sp.expand(disc-(w+1)*(1+z*w/4))==0,"Discriminant")
    # Singular fiber at w=-4/z, permitted and simple for z !=0,4.
    require(sp.cancel(disc.subs(w,-4/z))==0 and sp.cancel(sp.diff(disc,w).subs(w,-4/z))!=0,"Simple branch collision")
    require(sp.cancel((-4/z)*(-4/z+1))!=0 and alpha!=0,"Generic exclusions")
    chi_w=1-2;chi_cstar=1-1
    base=1*chi_w*chi_cstar
    branch_v=chi_w*(1-2)
    branch_h=chi_w*1
    intersection=2*(chi_w-1)+1
    # On strata away from a branch the corresponding square root has
    # two preimages; on its branch one. Inclusion-exclusion.
    full=4*base-2*branch_v-2*branch_h+intersection
    fixed_v=2*branch_v-intersection
    fixed_h=2*branch_h-intersection
    fixed_both=intersection
    # Fixing x7=x8 is h=0, fixing x2=x3 is v=0.
    dims=[5,4,4,3];chis=[full,fixed_h,fixed_v,fixed_both]
    traces=[(-1)**n*e for n,e in zip(dims,chis)]
    require(sum(traces)%len(group)==0,"Integral signed Euler index")
    index=sum(traces)//len(group)
    return dict(sector=230,generic_exclusions=["z=0","z=4"],
        polynomial_identity_verified=True,branch_identity_verified=True,
        discriminant=str(disc),branch_collision="-4/z",
        base_euler=base,branch_v_euler=branch_v,branch_h_euler=branch_h,
        branch_intersection_euler=intersection,
        fixed_loci=[dict(permutation=list(k),dimension=n,euler=e,signed_euler=t)
            for k,n,e,t in zip(group,dims,chis,traces)],
        determinant_twisted_signed_euler_index=index,candidate_count=lp.EXPECTED[230],
        index_matches=index==lp.EXPECTED[230],
        cohomology_concentration_proven=False,integer_index_top_sector_comparison_proven=False,
        concrete_candidate_independence_proven=False)


def validate_report(report,verify_files=True):
    require(report["status"]==lp.STATUS and report["ancestry_sha256"]==lp.ANCESTRY_SHA
        and report["completed"]==report["matched"]==13 and report["planned"]==14
        and report["formal_s_retention"]==0 and not report["full_closure_proven"]
        and not report["promotion_ready"],"Prior audit scope")
    records=report["records"]
    require(len(records)==14 and {r["sector"] for r in records}==set(lp.EXPECTED),"Sector inventory")
    require(report["sector230_critical_curve"]==lp.sector230_critical_curve(),"Critical curve")
    matches=[]
    for r in records:
        sec=r["sector"];code,order,method=lp.build_script(sec)
        fp=hashlib.sha256(code.encode()).hexdigest()
        require(r["script_sha256"]==fp and r["symmetry_order"]==order and r["method"]==method
            and r["candidate_count"]==lp.EXPECTED[sec],"Script or candidate scope")
        if verify_files:
            log=Path(r["log"])
            require(log.resolve().parent==lp.ROOT.resolve() and lp.sha(log)==r["log_sha256"],"Original per-sector log pin")
            require(lp.sha(lp.ROOT/f"sector{sec}_{fp}.sing")==fp,"Original script pin")
            raw=log.read_text(encoding="utf-8")
        if sec==230:
            require(not r["complete"] and r["returncode"]==1 and "invariant_dimension" not in r,"230 nonisolated scope")
            if verify_files:
                require("VP05_LP_DIM\n1\n" in raw and "VP05_LP_INVALID_DIM" in raw,"230 original log")
            continue
        require(r["complete"] and r["returncode"]==0 and r["count_matches"]
            and r["invariant_dimension"]==lp.EXPECTED[sec],"Prior count match")
        if verify_files:
            parsed=lp.parse_log(raw,method,order)
            require(all(r[k]==v for k,v in parsed.items()),"Prior log replay")
        matches.append(sec)
    return sorted(matches)


def main():
    source=lp.ROOT/REPORT_NAME
    require(lp.sha(source)==REPORT_SHA,"Prior report pin")
    prior=json.loads(source.read_text(encoding="utf-8"))
    matches=validate_report(prior)
    result=exact_euler()
    ROOT.mkdir(exist_ok=True)
    data=dict(status=STATUS,prior_report_sha256=REPORT_SHA,isolated_quotient_matches=matches,
        isolated_candidate_count=sum(lp.EXPECTED[s] for s in matches),sector230=result,
        combined_structural_matches=len(matches)+int(result["index_matches"]),
        formal_s_retention=0,concrete_candidate_independence_proven=False,
        full_closure_proven=False,promotion_ready=False)
    path=ROOT/f"report_{time.time_ns()}.json"
    with path.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2)
    print(STATUS,json.dumps(data),str(path),flush=True)


if __name__=="__main__":main()
