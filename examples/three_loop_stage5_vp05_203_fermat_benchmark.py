"""Read-only identical rational arithmetic benchmark on saved exact pivots."""
import hashlib,json,time,subprocess,re,os
from pathlib import Path
from sympy import QQ

ROOT=Path("output/vp05_stage5_203_coupled_exact")
FP="ece31bca01029a46ffbbde6f74ac5aa2aeec715bfdd6916ddc491dd29433c0eb"
def digest(x):
    h=hashlib.sha256()
    for s in json.JSONEncoder(sort_keys=True,separators=(",",":")).iterencode(x):h.update(s.encode())
    return h.hexdigest()
def run():
    dest=ROOT.parent/"vp05_stage5_203_fermat_benchmark";dest.mkdir(exist_ok=True)
    path=ROOT/("checkpoint_"+FP+".json")
    t=time.monotonic()
    env=json.loads(path.read_text(encoding="utf-8"));p=env["payload"]
    if digest(p)!=env["sha256"] or p["fingerprint"]!=FP or not p["dynamic_order"]:raise RuntimeError("Checkpoint integrity")
    if not 6630<=p["done"]<=7817 or len(p["pivots"])!=p["done"]:raise RuntimeError("Checkpoint scope")
    print("VP05_FERMAT_CHECKPOINT",json.dumps({"done":p["done"],"digest":env["sha256"],"load_s":time.monotonic()-t}),flush=True)
    # Sample actual dense saved pivot rows, including complex rational coefficients.
    # Select before parsing, avoiding conversion of all thousands of rows.
    ranked=sorted(p["pivots"],key=lambda kr:sum(len(v) for _,v in kr[1]),reverse=True)
    pairs=[]
    for k,row in ranked[:8]:
        vals=sorted((v for _,v in row if v!="1" and v!="0"),key=len,reverse=True)
        if len(vals)>=3:pairs.append((k,*vals[:3]))
    if not pairs:raise RuntimeError("No representative coefficients")
    F=QQ.frac_field("d","z")
    from sympy import sympify,Symbol
    loc={s:Symbol(s) for s in ("d","z")}
    def parse(s):
        if not re.fullmatch(r"[0-9dz+*/^(). \n\r-]+",s):raise ValueError("Unexpected expression syntax")
        return F.from_sympy(sympify(s.replace("^","**"),locals=loc))
    def ferm(s):return s.replace("**","^")
    # One Fermat process for all cases; compare output using exact domain equality.
    discovery=subprocess.run(["wsl.exe","--","sh","-lc",'command -v fer64 || command -v fermat || find /home /opt /usr/local -type f -name fer64 -print 2>/dev/null | head -1'],capture_output=True,text=True,timeout=60)
    exe=discovery.stdout.strip().splitlines()
    if not exe:raise RuntimeError("Fermat executable not found")
    exe=exe[0].strip()
    print("VP05_FERMAT_DISCOVERY",exe,flush=True)
    # Keep expressions on separate lines and use distinct printed integer markers.
    lines=["&(J=d);","&(J=z);","&(t=0);"]
    for i,(_,a,b,c) in enumerate(pairs):
        lines.extend([str(987654321000+i*2)+";","("+ferm(a)+")-("+ferm(b)+")*("+ferm(c)+");",str(987654321001+i*2)+";"])
    lines.append("&q;")
    script="\n".join(lines)+"\n"
    stamp=str(time.time_ns());(dest/(stamp+".frm")).write_text(script,encoding="ascii")
    t=time.monotonic()
    try:
        r=subprocess.run(["wsl.exe","--","timeout","--kill-after=5s","600s",exe],input=script,capture_output=True,text=True,timeout=620)
    except subprocess.TimeoutExpired as e:
        print("VP05_FERMAT_TIMEOUT",str(e),flush=True);raise
    fermat_s=time.monotonic()-t
    (dest/(stamp+".stdout.txt")).write_text(r.stdout,encoding="utf-8")
    (dest/(stamp+".stderr.txt")).write_text(r.stderr,encoding="utf-8")
    print("VP05_FERMAT_PROCESS",json.dumps({"returncode":r.returncode,"elapsed_s":fermat_s}),flush=True)
    if r.returncode:raise RuntimeError("Fermat execution failed; inspect transcript")
    # Fail closed on unexpected output formatting, never accept a sampled match.
    rows=[];t=time.monotonic()
    for i,(k,a,b,c) in enumerate(pairs):
        st=time.monotonic();x,y,z=map(parse,(a,b,c));parsed_s=time.monotonic()-st
        st=time.monotonic();expected=x-y*z;arith_s=time.monotonic()-st
        rows.append({"key":k,"input_chars":[len(a),len(b),len(c)],"sympy_parse_s":parsed_s,"sympy_arithmetic_s":arith_s,"expected":str(F.to_sympy(expected))})
    sympy_s=time.monotonic()-t
    for i,row in enumerate(rows):
        start=str(987654321000+i*2);end=str(987654321001+i*2)
        # Echoes/prompts differ by version; accept only an isolated expression
        # between isolated marker output lines.
        m=re.search(r"(?m)^\\s*"+start+r"\\s*$([\\s\\S]*?)^\\s*"+end+r"\\s*$",r.stdout)
        row["exact_match"]=False
        if m:
            candidate=m.group(1).strip().strip(">; ").strip()
            try:row["exact_match"]=parse(candidate)==parse(row["expected"])
            except (ValueError,TypeError,ZeroDivisionError):pass
    result={"status":"FERMAT_BENCHMARK_MATCH" if all(x["exact_match"] for x in rows) else "FERMAT_BENCHMARK_OUTPUT_REVIEW_REQUIRED","checkpoint":str(path),"checkpoint_digest":env["sha256"],"done":p["done"],"cases":rows,"fermat_wall_s":fermat_s,"sympy_wall_s":sympy_s,"sympy_arithmetic_s":sum(x["sympy_arithmetic_s"] for x in rows),"production_inserted":False,"proof":False}
    report=dest/(stamp+".json");report.write_text(json.dumps(result),encoding="utf-8")
    print("VP05_FERMAT_BENCHMARK_REPORT",report,flush=True)
    print("VP05_FERMAT_BENCHMARK_SUMMARY",json.dumps({k:v for k,v in result.items() if k!="cases"}),flush=True)
if __name__=="__main__":run()
