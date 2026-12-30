"""Exact finite critical-algebra localization without a new Groebner basis.

For A finite dimensional over QQ(z), localization by D is the stable
image of multiplication by D. If N >= dim A, rank of D**N times the
candidate symbols equals their rank in A[D^-1]. Separate Hessian and
coordinate-boundary localizations to diagnose previous rank deficits.
Sec230 has dimension one, so use its existing genuine localization to
test the single kernel direction from the explicit critical conic.
No formal top-sector period comparison or retention assertion.
"""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path
import sympy as sp
from examples import three_loop_stage5_vp05_s_candidate_symbols as sym

lp=sym.lp
require=lp.require
SOURCE="report_1798589253157488300.json"
SHA="cf7aa29086326a3408f4e1aefd12546652c435cbfbbaccefece875a84a71bf87"
ROOT=Path("output/vp05_stage5_s_symbol_localization")
STATUS="VP05_S_SYMBOL_LOCALIZATION_NOT_RETENTION"
SECTORS=(230,231,237,238,239)


def single(lines,marker):
    vals=[int(lines[i+1]) for i,x in enumerate(lines) if x==marker]
    require(len(vals)==1,"Missing or duplicate "+marker)
    return vals[0]


def scheme_prefix(raw,n,sec):
    lines=[x.strip() for x in raw.splitlines()]
    require(not any(x.startswith("?") or "VP05_LP_INVALID" in x for x in lines),"Invalid prior solver log")
    require(single(lines,"VP05_SYMBOL_SCHEME_DIM")==int(sec==230)
        and single(lines,"VP05_SYMBOL_SCHEME_RANK")==n,"Prior scheme rank")
    require(lines.count("VP05_SYMBOL_REGULAR_START")==1,"Missing localization marker")
    return n


def audit_source(report,check_files=True):
    require(report["status"]==sym.STATUS and report["completed"]==12 and report["full_scheme_rank"]==12
        and report["full_regular_rank"]==9 and report["planned"]==14
        and report["euler_sha256"]==sym.EULER_SHA and report["canonical_sign_flipped_lines"]==[1,2,3,4]
        and report["formal_s_retention"]==0 and not report["promotion_ready"],"Prior symbol report scope")
    records=report["records"];require(len(records)==14 and {r["sector"] for r in records}==set(lp.EXPECTED),"Prior sector scope")
    by={}
    for r in records:
        sec=r["sector"];keys=list(map(tuple,r["candidates"]));n=lp.EXPECTED[sec]
        require(r["candidate_count"]==len(keys)==n,"Prior count")
        code=sym.build(sec,keys);fp=hashlib.sha256(code.encode()).hexdigest()
        require(fp==r["script_sha256"],"Prior script regeneration")
        if check_files:
            script=lp.ROOT/f"sector{sec}_symbols_{fp}.sing";log=Path(r["log"])
            require(log.resolve().parent==lp.ROOT.resolve() and lp.sha(log)==r["log_sha256"]
                and lp.sha(script)==fp,"Prior original pins")
            raw=log.read_text(encoding="utf-8")
            scheme_prefix(raw,n,sec)
        if sec in (237,239):
            require(not r["complete"] and r["returncode"]==124,"Expected prior localization timeout")
            if check_files:
                require("VP05_SYMBOL_REGULAR_RANK" not in raw and "VP05_LP_COMPLETE" not in raw,"Unexpected timeout completion")
        else:
            require(r["complete"] and r["returncode"]==0 and r["full_scheme_rank"],"Prior full scheme rank")
            if check_files:require(all(r[k]==v for k,v in sym.parse(raw,n).items()),"Prior exact log replay")
        by[sec]=r
    return by


def build_finite(sec,keys):
    require(sec in SECTORS and sec!=230,"Finite sector scope")
    code=sym.build(sec,keys)
    prefix,tail=code.split("poly D=det(H)*",1)
    active=tail.split(";",1)[0]
    # Reuse the same scheme and the same polynomial symbols from earlier.
    # Every C entry is a nonzero original symbol. Multiply inside the loop
    # so zero products cannot shorten or reorder the input ideal.
    lines=[
        'if (dim(B0)!=0) { print("VP05_LP_INVALID_DIM"); quit; }',
        "int N=vdim(B0);",
        'if (N<=0 || N>10000) { print("VP05_LP_INVALID_LENGTH"); quit; }',
        "proc stable_power(poly F, ideal Q, int N) {",
        " poly p=reduce(F,Q); int e=1;",
        " while (e<N) { p=reduce(p*p,Q); e=e*2; }",
        " return(p);",
        "}",
        "proc weighted_rank(ideal C, ideal B, poly W) {",
        " ideal P=0; int n=0; int i,j,m; poly p;",
        " for (i=1;i<=size(C);i++) {",
        "  p=reduce(C[i]*W,B);",
        "  while (p!=0) {",
        "   m=0;",
        "   for (j=1;j<=n;j++) { if (leadmonom(p)==leadmonom(P[j])) { m=j; break; } }",
        "   if (m==0) { n=n+1; P[n]=p/leadcoef(p); break; }",
        "   p=p-leadcoef(p)*P[m];",
        "  }",
        " }",
        " return(n);",
        "}",
        'print("VP05_LOC_ALGEBRA_LENGTH");',"print(N);",
        "poly HH=reduce(det(H),B0);","poly XX=reduce("+active+",B0);",
        "poly PH=stable_power(HH,B0,N);","poly PX=stable_power(XX,B0,N);",
        "poly PB=reduce(PH*PX,B0);",
        'if (reduce(PB-stable_power(reduce(HH*XX,B0),B0,N),B0)!=0) { print("VP05_LP_INVALID_PRODUCT"); quit; }',
        "ideal U=kbase(B0);"]
    for label,m in (("HESSIAN","PH"),("BOUNDARY","PX"),("BOTH","PB")):
        lines+=['print("VP05_LOC_'+label+'_LENGTH");',f"print(weighted_rank(U,B0,{m}));",
                'print("VP05_LOC_'+label+'_RANK");',f"print(weighted_rank(C,B0,{m}));"]
    lines+=['print("VP05_LP_COMPLETE");',"quit;"]
    return prefix+"\n".join(lines)+"\n"


def build_230(keys):
    curve=sym.curve_symbol_rank(keys)
    require(curve["rank"]==2 and curve["remainders"][1:]==["-32/3","1"],"Known curve kernel")
    x,z,G,values=sym.symbols(230,keys);b,t=sp.symbols("b t")
    require(len(values)==3 and values[2]==1,"Scalar symbol")
    # 3 * second + 32 * scalar vanishes identically on the conic.
    combo=lp.singular_integer_polynomial(3*values[1]+32*values[2],(b,t,*x),z)
    code=sym.build(230,keys)
    prefix=code.split('print("VP05_LP_COMPLETE");',1)[0]
    return prefix+"poly W=reduce("+combo+",K0);\n"+'print("VP05_LOC_CURVE_KERNEL_NONZERO");\nif (W==0) { print(0); } else { print(1); }\nprint("VP05_LP_COMPLETE");\nquit;\n'


def parse(raw,sec,n):
    lines=[x.strip() for x in raw.splitlines()]
    require(not any(x.startswith("?") or "VP05_LP_INVALID" in x for x in lines)
        and lines.count("VP05_LP_COMPLETE")==1,"Solver incomplete")
    require(single(lines,"VP05_SYMBOL_SCHEME_RANK")==n and single(lines,"VP05_SYMBOL_SCHEME_DIM")==int(sec==230),"Scheme mismatch")
    if sec==230:
        q=sym.parse(raw,n);v=single(lines,"VP05_LOC_CURVE_KERNEL_NONZERO")
        require(v in (0,1) and q["regular_rank"]==2,"Curve complement scope")
        return dict(regular_rank=2,curve_rank=2,curve_kernel_nonzero=bool(v),
                    union_curve_and_regular_rank=2+v)
    N=single(lines,"VP05_LOC_ALGEBRA_LENGTH")
    rec=dict(algebra_length=N)
    for tag in ("HESSIAN","BOUNDARY","BOTH"):
        L=single(lines,"VP05_LOC_"+tag+"_LENGTH");r=single(lines,"VP05_LOC_"+tag+"_RANK")
        require(0<=L<=N and 0<=r<=min(n,L),"Invalid localized rank")
        rec[tag.lower()+"_length"]=L;rec[tag.lower()+"_rank"]=r
    require(rec["both_rank"]<=min(rec["hessian_rank"],rec["boundary_rank"])
        and rec["both_length"]<=min(rec["hessian_length"],rec["boundary_length"]),"Localization monotonicity")
    return rec


def main():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    ap=argparse.ArgumentParser()
    ap.add_argument("--sector",type=int,choices=SECTORS)
    ap.add_argument("--seconds",type=int,default=600)
    args=ap.parse_args();require(1<=args.seconds<=43200,"Time budget")
    source=link.load_pin(sym.ROOT/SOURCE,SHA);by=audit_source(source)
    manifest=link.load_pin(link.MANIFEST,link.MANIFEST_SHA);masters=link.keys(manifest["candidate_masters"])
    require(len(masters)==63 and all(set(map(tuple,r["candidates"]))=={k for k in masters if link.sector(k)==s}
        for s,r in by.items()),"Exact manifest identities")
    w.j.check_host();no_wsl_solver_or_guard();ROOT.mkdir(exist_ok=True)
    records=[];sectors=[args.sector] if args.sector else list(SECTORS);start=time.monotonic()
    for sec in sectors:
        w.j.check_host();keys=list(map(tuple,by[sec]["candidates"]))
        code=build_230(keys) if sec==230 else build_finite(sec,keys)
        fp=hashlib.sha256(code.encode()).hexdigest();script=lp.ROOT/f"sector{sec}_loc_{fp}.sing"
        if not script.exists():
            with script.open("x",encoding="utf-8",newline="\n") as f:f.write(code)
        require(lp.sha(script)==fp,"New script pin")
        checkpoint=ROOT/f"sector{sec}_{fp}_complete.json"
        if checkpoint.exists():
            r=json.loads(checkpoint.read_text(encoding="utf-8"));log=Path(r["log"])
            require(r["sector"]==sec and r["script_sha256"]==fp and r["complete"] and log.resolve().parent==lp.ROOT.resolve()
                and lp.sha(log)==r["log_sha256"],"Checkpoint scope")
            require(all(r[k]==v for k,v in parse(log.read_text(encoding="utf-8"),sec,len(keys)).items()),"Checkpoint replay")
            records.append(r);print("VP05_LOC_REUSE",json.dumps(r),flush=True);continue
        log=lp.ROOT/f"sector{sec}_loc_{fp}_{time.time_ns()}.log"
        print("VP05_LOC_RUN",sec,flush=True)
        p=subprocess.run(["wsl.exe","--exec","bash","-c",
            "set -o pipefail; tr -d '\\r' < examples/run_vp05_s_generic_lp_guard.sh | bash -s -- \"$1\" \"$2\" \"$3\"",
            "vp05",script.as_posix(),log.as_posix(),str(args.seconds)])
        r=dict(sector=sec,candidate_count=len(keys),script_sha256=fp,log=str(log),returncode=p.returncode,complete=False)
        if log.is_file():r["log_sha256"]=lp.sha(log)
        if p.returncode==0:
            try:
                r.update(parse(log.read_text(encoding="utf-8"),sec,len(keys)))
                if sec in (231,238):require(r["both_rank"]==by[sec]["regular_rank"],"Prior independent localization disagreement")
                r["complete"]=True
                with checkpoint.open("x",encoding="utf-8") as f:json.dump(r,f,indent=2)
            except (RuntimeError,ValueError,OSError) as e:r["issue"]=str(e)
        records.append(r);print("VP05_LOC_RESULT",json.dumps(r),flush=True)
        if p.returncode in (126,130):break
    path=ROOT/f"report_{time.time_ns()}.json"
    with path.open("x",encoding="utf-8") as f:json.dump(dict(status=STATUS,source_sha256=SHA,prior_scheme_matches=14,
        prior_scheme_candidate_count=46,records=records,planned=len(sectors),completed=sum(r["complete"] for r in records),
        concrete_candidate_independence_proven=False,formal_s_retention=0,full_closure_proven=False,promotion_ready=False),f,indent=2)
    print(STATUS,str(path),time.monotonic()-start,flush=True)


if __name__=="__main__":main()
