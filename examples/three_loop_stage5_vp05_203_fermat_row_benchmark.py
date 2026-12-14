"""Read-only actual IBP row benchmark from the pinned exact checkpoint.
Fermat batches all coefficients of each elimination step; no production writes.
"""
import json, hashlib, time, re, subprocess, sys
from pathlib import Path
from sympy import QQ
from examples import three_loop_stage5_vp05_203_coupled_exact as e
from examples import three_loop_stage5_vp05_203_fermat_benchmark as prior

FP=prior.FP
PIN="9c2de79bcc6e40c2d93e5b0c487096ba401492916c405385fecd223d6b5d7c8c"
EXE="/home/yamatoyamato/fermat/Ferl7/fer64"
F=QQ.frac_field("d","z")
# Parse exact rational coefficients; no floating-point evaluation.
def parse(text):
    text=re.sub(r"\s+","",text)
    if not re.fullmatch(r"[0-9dz+*/^().-]+",text):raise ValueError("Unexpected coefficient syntax")
    return F.from_sympy(e.sp.sympify(text.replace("^","**"),locals={s:e.sp.Symbol(s) for s in ("d","z")}))

def normalize(text):
    text="".join(line for line in text.splitlines() if line.strip()!=">")
    text=re.sub(r"\s+","",text.replace("\x60",""))
    # Fermat prints an optional decimal approximation after an exact rational.
    # Accept only the known complete format, never parse its decimal portion.
    m=re.fullmatch(r"([+-]?\d+/[1-9]\d*);or[+-]?\d+\.\d+",text)
    if m:text=m.group(1)
    if not re.fullmatch(r"[0-9dz+*/^()-]+",text):raise ValueError("Unexpected Fermat output: "+repr(text[:160]))
    return re.sub(r"(?<=[0-9dz)])(?=[dz(])","*",text).replace("^","**")

def extract(stdout,count):
    lines=stdout.splitlines()
    positions={}
    for i,line in enumerate(lines):
        s=line.strip()
        if s.isdigit() and 987654321000<=int(s)<987654321000+2*count:
            n=int(s)
            if n in positions:raise ValueError("Duplicate marker")
            positions[n]=i
    if len(positions)!=2*count:raise ValueError("Missing markers")
    indices=[positions[987654321000+i] for i in range(2*count)]
    if indices!=sorted(indices):raise ValueError("Marker order")
    return [normalize("\n".join(lines[indices[i]+1:indices[i+1]])) for i in range(0,len(indices),2)]

def fermat_batch(expressions, dest, serial):
    lines=["&(J=d);","&(J=z);","&(t=0);"]
    for i,x in enumerate(expressions):
        lines.extend([str(987654321000+2*i)+";",x.replace("**","^")+";",str(987654321001+2*i)+";"])
    script="\n".join(lines+["&q;"])+"\n"
    t=time.monotonic()
    r=subprocess.run(["wsl.exe","--","timeout","--kill-after=5s","120s",EXE],input=script,capture_output=True,text=True,timeout=135)
    wall=time.monotonic()-t
    if r.returncode or r.stderr.strip():
        (dest/f"failure_{serial}.frm").write_text(script,encoding="ascii")
        (dest/f"failure_{serial}.stdout.txt").write_text(r.stdout,encoding="utf-8")
        (dest/f"failure_{serial}.stderr.txt").write_text(r.stderr,encoding="utf-8")
        raise RuntimeError("Fermat subprocess failed")
    try:
        t=time.monotonic();out=extract(r.stdout,len(expressions));parse_s=time.monotonic()-t
    except Exception:
        (dest/f"failure_{serial}.stdout.txt").write_text(r.stdout,encoding="utf-8")
        (dest/f"failure_{serial}.frm").write_text(script,encoding="ascii")
        raise
    return out,wall,parse_s

def run():
    sys.setrecursionlimit(20000)
    st=time.monotonic()
    dest=prior.ROOT.parent/"vp05_stage5_203_fermat_row_benchmark";dest.mkdir(exist_ok=True)
    dest=dest/str(time.time_ns());dest.mkdir()
    path=prior.ROOT/("checkpoint_"+FP+".json")
    env=json.loads(path.read_text(encoding="utf-8"));payload=env["payload"]
    if prior.digest(payload)!=env["sha256"] or env["sha256"]!=PIN or payload["fingerprint"]!=FP or payload["done"]!=7209 or not payload["dynamic_order"]:raise RuntimeError("Pinned checkpoint mismatch")
    piv={tuple(k):{tuple(h):v for h,v in row} for k,row in payload["pivots"]}
    if len(piv)!=7209:raise RuntimeError("Pivot inventory")
    wpath=e.ROOT.parent/"vp05_stage5_203_coupled_witness"/"report_1797119066104011500.json"
    e.b.r.check_pins({str(wpath):"02dbe5603f20c80317b8e127ae532bc62a8d64d1b263bea938638f5fd5de8d6e",str(e.g.SOURCE):e.g.SHA,str(e.g.RECEIPT):e.g.RECEIPT_SHA})
    w=e.b.v.load(wpath);src=e.b.v.load(e.g.SOURCE)
    pins=dict(src["evidence"]);e.b.r.check_pins(pins)
    masters={tuple(k) for k in w["masters"]};targets={tuple(x["target"]) for x in w["targets"]}|{tuple(k) for k in w["free_targets"]}
    if len(masters)!=63 or len(targets)!=10 or masters&targets:raise RuntimeError("Scope")
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    if any(k in masters or r.get(k)!="1" or any(h!=k and order(h)>=order(k) for h in r) for k,r in piv.items()):raise RuntimeError("Saved triangular structure")
    # Regenerate next source directly from pinned original IBP and exact lower rules.
    lower={}
    def add(k,r):
        if not set(r)<=masters:raise RuntimeError("Lower support")
        if k in masters:
            delta={k:e.sp.S.One};e.a.add(delta,r,-1)
            if delta:raise RuntimeError("Protected identity")
        elif k in lower:e.o.s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    for x in src["exact_rules"]:add(tuple(x["target"]),e.p.decode(x["row"]))
    for k,v in src["auxiliary_exact_rules"]:add(tuple(k),e.p.decode(v))
    old=e.o.e.joint.pa.ROOT/"report_1796816194363796400.json"
    if str(old) not in pins:raise RuntimeError("Parent pin")
    for k,v in e.b.v.load(old)["integrated_rules"]:add(tuple(k),e.o.e.joint.pa.s.lower.decode(v))
    kernel=e.a.old.build_kernel(e.a.old.build_family_spec("VP05_full").propagators)
    if e.a.old.digest(kernel)!=e.a.f.e.b.c.PIN:raise RuntimeError("Kernel mismatch")
    i=payload["done"];node=w["nodes"][i];source=next(s for s in w["sources"] if s["id"]==node["source"])
    if source["id"]<0:raw=e.p.decode(e.b.v.load(e.g.RECEIPT)["equations"][source["symmetry_index"]])
    else:
        k=tuple(source["seed"]);ij=tuple(source["derivative"])
        if ij not in kernel or e.f.cov.sector(k)&203!=e.f.cov.sector(k):raise RuntimeError("Source scope")
        raw=e.f.p.q.exact_row(k,kernel[ij],*ij)
    raw=e.o.reduce_row(raw,lower)
    row={k:str(v) for k,v in raw.items() if v!=0}
    # Benchmark up to five real successive pivot eliminations on the same row.
    # Check every output in QQ(d,z) before using it in the next step.
    records=[]
    for step in range(5):
        if not row:break
        k=max(row,key=order)
        if k not in piv:break
        coeff=row[k];other=piv[k];cols=sorted(other)
        expressions=["("+row.get(h,"0")+")-("+coeff+")*("+other[h]+")" for h in cols]
        ans,wall,format_s=fermat_batch(expressions,dest,step)
        t=time.monotonic();c=parse(coeff);lhs=[parse(row.get(h,"0")) for h in cols];rhs=[parse(other[h]) for h in cols];input_s=time.monotonic()-t
        t=time.monotonic();expected=[x-c*y for x,y in zip(lhs,rhs)];sym_s=time.monotonic()-t
        t=time.monotonic();actual=[parse(x) for x in ans];verify_s=time.monotonic()-t
        if actual!=expected:raise RuntimeError("Exact row coefficient mismatch")
        for h,v,s in zip(cols,actual,ans):
            if v:row[h]=s
            else:row.pop(h,None)
        if k in row:raise RuntimeError("Pivot did not cancel")
        rec={"step":step,"pivot":k,"columns":len(cols),"fermat_wall_s":wall,"fermat_format_s":format_s,"sympy_input_s":input_s,"sympy_arithmetic_s":sym_s,"fermat_output_exact_parse_s":verify_s,"exact_match":True,"remaining_terms":len(row)}
        records.append(rec);print("VP05_FERMAT_ROW_STEP",json.dumps(rec),flush=True)
    e.b.r.check_pins(pins)
    report={"status":"FERMAT_REAL_ELIMINATION_PREFIX_MATCH" if records else "FERMAT_NO_ELIMINATION_IN_NEXT_SOURCE","checkpoint_digest":PIN,"done":7209,"source_index":i,"source":source,"steps":records,"remaining_row":[[list(k),v] for k,v in sorted(row.items())],"elapsed_s":time.monotonic()-st,"production_inserted":False,"proof":False}
    out=dest/"report.json";out.write_text(json.dumps(report),encoding="utf-8")
    print("VP05_FERMAT_ROW_REPORT",out,flush=True)
if __name__=="__main__":run()
