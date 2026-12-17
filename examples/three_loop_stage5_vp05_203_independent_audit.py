"""Exact quotient-space verification of the completed VP05 coupled reduction.

Let P be the m triangular saved pivot rows, R the m regenerated source rows.
The quotient map N defined by P has ker(N)=span(P). Verify N(R_i)=0
over QQ(d,z) and rank(R)>=m via independently replayed modular witness.
Then span(R)=span(P), so the eight independently checked normal forms
are source consequences. Conditional on the pinned lower/symmetry rules.
No production changes; DB transactions checkpoint each completed row.
"""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time

import sympy
from sympy import QQ

F = QQ.frac_field("d", "z")
D, Z = sympy.symbols("d z")
REPORT_SHA = "de6b0678922ea6d0c3617d07b464280db12553e02d1294c0486d5de7df81d2a2"
BASE_SHA = "9c2de79bcc6e40c2d93e5b0c487096ba401492916c405385fecd223d6b5d7c8c"
BASE_FP = "ece31bca01029a46ffbbde6f74ac5aa2aeec715bfdd6916ddc491dd29433c0eb"
DELTA_FP = "13b7dc70613bf94e4d0bb94bcc1ce9293905b4b49b20a9542bed02ba886e06f9"
WITNESS_SHA = "02dbe5603f20c80317b8e127ae532bc62a8d64d1b263bea938638f5fd5de8d6e"
N = 7817

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def digest(data):
    h = hashlib.sha256()
    for chunk in json.JSONEncoder(sort_keys=True, separators=(",", ":")).iterencode(data):
        h.update(chunk.encode())
    return h.hexdigest()

def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as inp:
        for block in iter(lambda: inp.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def load(path):
    with Path(path).open(encoding="utf-8") as inp:
        return json.load(inp)

def parse(text):
    require(isinstance(text, str) and re.fullmatch(r"[0-9dz+*/^(). \r\n-]+", text), "Coefficient syntax")
    return F.from_sympy(sympy.sympify(text.replace("^", "**"), locals={"d":D,"z":Z}))

def decode(row):
    ans = {tuple(k):parse(v) for k,v in row}
    require(len(ans)==len(row) and all(ans.values()), "Duplicate or zero coefficient")
    return ans

def encode(row):
    return [[list(k),str(F.to_sympy(v))] for k,v in sorted(row.items())]

def add_scaled(out, row, c):
    for k,v in row.items():
        q = out.get(k,F.zero)+c*v
        if q:
            out[k]=q
        else:
            out.pop(k,None)

def project(row, normal):
    result={}
    for k,c in row.items():
        add_scaled(result,normal(k),c)
    return result

def pivot_normal(key, row, normal):
    require(row.get(key)==F.one, "Nonunit exact pivot")
    return project({k:-v for k,v in row.items() if k!=key},normal)

def mod_value(value, point):
    prime,d,z=point
    def poly(p):
        total=0
        for (i,j),c in p.items():
            coeff=int(c.numerator)*pow(int(c.denominator)%prime,-1,prime)%prime
            total=(total+coeff*pow(d,i,prime)*pow(z,j,prime))%prime
        return total
    den=poly(value.denom)
    require(den!=0,"Singular source denominator at rank point")
    return poly(value.numer)*pow(den,-1,prime)%prime

def modular_rank_step(raw, node, previous, order, prime):
    """Replay proposed dependency multipliers, then verify independent leading column."""
    row=dict(raw)
    k=tuple(node["key"])
    for dep,c in node["deps"]:
        h=tuple(dep)
        require(0<c<prime and row.get(h)==c and max(row,key=order)==h,"Modular witness multiplier/order")
        pivot=previous(h)
        require(pivot.get(h)==1,"Modular pivot unit")
        for q,v in pivot.items():
            u=(row.get(q,0)-c*v)%prime
            if u: row[q]=u
            else: row.pop(q,None)
    scale=node["scale"]
    require(row and max(row,key=order)==k and 0<scale<prime and row[k]*scale%prime==1,"Modular witness rank pivot/scale")
    return {h:v*scale%prime for h,v in row.items()}

def structural(piv, order, masters):
    free=sorted({h for row in piv.values() for h in row if h not in piv})
    bits={h:1<<i for i,h in enumerate(free)}
    widths=[]; work=0
    for k in sorted(piv,key=order):
        row=piv[k]
        require(k not in masters and row.get(k)=="1" and all(h==k or order(h)<order(k) for h in row),"Saved pivot structure")
        mask=0
        for h in row:
            if h!=k:
                mask|=bits[h];work+=bits[h].bit_count()
        bits[k]=mask;widths.append(mask.bit_count())
    return {"pivot_count":len(piv),"structural_free_columns":len(free),"max_normal_width_bound":max(widths,default=0),"sum_normal_width_bound":sum(widths),"projection_term_updates_bound":work}

class Ledger:
    def __init__(self,path,fp):
        self.db=sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA synchronous=FULL")
            self.db.execute("CREATE TABLE IF NOT EXISTS meta (fp TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS rows (phase TEXT, idx INTEGER, key TEXT, payload TEXT, sha TEXT, PRIMARY KEY(phase,idx), UNIQUE(phase,key))")
            old=self.db.execute("SELECT fp FROM meta").fetchall()
            if not old:
                require(not self.db.execute("SELECT 1 FROM rows LIMIT 1").fetchone(),"Orphan checkpoint")
                self.db.execute("INSERT INTO meta VALUES (?)",(fp,));self.db.commit()
            else:
                require(old==[(fp,)],"Audit checkpoint fingerprint")
        except BaseException:
            self.db.close()
            raise
    def close(self):
        self.db.close()
    def count(self,phase,keys):
        rows=self.db.execute("SELECT idx,key,payload,sha FROM rows WHERE phase=? ORDER BY idx",(phase,))
        n=0
        for i,k,payload,sha in rows:
            require(i==n and n<len(keys) and k==json.dumps(keys[n]) and hashlib.sha256(payload.encode()).hexdigest()==sha,"Audit checkpoint prefix/digest")
            n+=1
        return n
    def put(self,phase,i,k,row):
        raw=json.dumps(row,separators=(",",":"))
        with self.db:
            self.db.execute("INSERT INTO rows VALUES (?,?,?,?,?)",(phase,i,json.dumps(k),raw,hashlib.sha256(raw.encode()).hexdigest()))
    def get(self,phase,k):
        rec=self.db.execute("SELECT payload,sha FROM rows WHERE phase=? AND key=?",(phase,json.dumps(k))).fetchone()
        require(rec is not None and hashlib.sha256(rec[0].encode()).hexdigest()==rec[1],"Audit checkpoint row")
        return json.loads(rec[0])

def table(rows):
    ans={}
    for k,r in rows:
        k=tuple(k); row={tuple(h):v for h,v in r}
        require(k not in ans and len(row)==len(r),"Duplicate pivot or column")
        ans[k]=row
    return ans

def emit(tag,**data):
    print(tag,json.dumps(data),flush=True)

def run():
    # Host-specific dependencies are imported only for production data.
    from examples import three_loop_stage5_vp05_203_coupled_exact as e
    sys.setrecursionlimit(20000)
    st=time.monotonic(); deadline=st+43000
    root=Path("output")
    base=root/"vp05_stage5_203_coupled_exact"/("checkpoint_"+BASE_FP+".json")
    delta=root/"vp05_stage5_203_hybrid"/("checkpoint_"+DELTA_FP+".json")
    receipt=root/"vp05_stage5_203_hybrid"/"report_1797465071764375600.json"
    witness=root/"vp05_stage5_203_coupled_witness"/"report_1797119066104011500.json"
    require(file_hash(receipt)==REPORT_SHA and file_hash(witness)==WITNESS_SHA,"Report/witness pin")
    report=load(receipt);w=load(witness)
    require(report["status"]=="VP05_HYBRID_COMPLETE_PENDING_INDEPENDENT_AUDIT" and report["done"]==report["total"]==N and not report["unresolved"] and report["base_digest"]==BASE_SHA and all(report[x] is False for x in ("production_inserted","full_closure_proven","promotion_ready")),"Report state")
    require(Path(report["checkpoint"]).resolve()==delta.resolve() and Path(report["base"]).resolve()==base.resolve(),"Report paths")
    pins=report["evidence"];e.b.r.check_pins(pins)
    require(file_hash(e.g.SOURCE)==e.g.SHA and file_hash(e.g.RECEIPT)==e.g.RECEIPT_SHA,"Source/symmetry pin")
    src=load(e.g.SOURCE)
    lower_path=e.j.s.lower.SOURCE
    require(pins.get(str(lower_path))==e.j.s.lower.SHA,"Boundary pin")
    boundary=load(lower_path)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    require(len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==10,"Residual scope")
    targets=residuals[0];free={tuple(k) for k in w["free_targets"]};wanted=targets-free
    require(len(masters)==63 and masters=={tuple(k) for k in w["masters"]} and not masters&targets and len(free)==2 and free<=targets and len(wanted)==8,"Scope")
    rules={tuple(x["target"]):decode(x["row"]) for x in report["rules"]}
    require(len(report["rules"])==8 and set(rules)==wanted and all(set(r)<=masters|free for r in rules.values()),"Report rules scope")
    env=load(base);p=env["payload"]
    require(digest(p)==env["sha256"]==BASE_SHA and p["fingerprint"]==BASE_FP and p["done"]==7209 and p["dynamic_order"] is True,"Base integrity")
    piv=table(p["pivots"]);require(len(piv)==7209,"Base pivot count");del env,p
    env=load(delta);p=env["payload"];delta_sha=digest(p)
    require(delta_sha==env["sha256"] and p["fingerprint"]==DELTA_FP and p["base_digest"]==BASE_SHA and p["done"]==N and p["active"] is None,"Final delta integrity")
    added=table(p["added"]);require(len(added)==N-7209 and not piv.keys()&added.keys(),"Delta inventory")
    piv.update(added);del env,p,added
    require(len(piv)==N and set(piv)&targets==wanted,"Exact pivot scope")
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    shape=structural(piv,order,masters)
    emit("VP05_INDEPENDENT_AUDIT_STRUCTURE",**shape)
    nodes=w["nodes"];sources={x["id"]:x for x in w["sources"]}
    mkeys=[tuple(x["key"]) for x in nodes]
    require(len(nodes)==len(sources)==len(w["sources"])==len(set(mkeys))==N and {x["source"] for x in nodes}==set(sources),"Source inventory")
    seen=set()
    for node in nodes:
        require(all(tuple(h) in seen for h,c in node["deps"]),"Witness chronological dependency")
        seen.add(tuple(node["key"]))
    point=tuple(w["point"]);prime=point[0]
    require(point==(1000003,17,7),"Pinned rank point")
    lower={}
    def add(k,r):
        require(set(r)<=masters,"Lower support")
        if k in masters:
            require(decode([[list(h),str(v)] for h,v in r.items()])=={k:F.one},"Protected identity")
        elif k in lower:e.o.s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    for x in src["exact_rules"]:add(tuple(x["target"]),e.p.decode(x["row"]))
    for k,r in src["auxiliary_exact_rules"]:add(tuple(k),e.p.decode(r))
    old=e.o.e.joint.pa.ROOT/"report_1796816194363796400.json"
    require(str(old) in pins,"Parent pin")
    for k,r in load(old)["integrated_rules"]:add(tuple(k),e.o.e.joint.pa.s.lower.decode(r))
    kernel=e.a.old.build_kernel(e.a.old.build_family_spec("VP05_full").propagators)
    require(e.a.old.digest(kernel)==e.a.f.e.b.c.PIN,"Kernel pin")
    sym=load(e.g.RECEIPT)["equations"]
    # Fingerprint covers immutable input payloads and code used to regenerate sources.
    module_hashes={name:file_hash(mod.__file__) for name,mod in sorted(sys.modules.items()) if name.startswith(("examples.","qedcalc.")) and getattr(mod,"__file__",None) and str(mod.__file__).endswith(".py")}
    fingerprint=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(__file__),"modules":module_hashes,"sympy":sympy.__version__})
    dest=root/"vp05_stage5_203_independent_audit";dest.mkdir(exist_ok=True)
    ck=dest/("checkpoint_"+fingerprint+".sqlite3")
    ledger=Ledger(ck,fingerprint)
    try:
        keys=sorted(piv,key=order)
        ndone=ledger.count("normal",keys);sdone=ledger.count("source",mkeys)
        require(not sdone or ndone==N,"Source phase without quotient")
        emit("VP05_INDEPENDENT_AUDIT_START",normal_done=ndone,source_done=sdone,total=N,checkpoint=str(ck),elapsed_s=time.monotonic()-st)
        @lru_cache(maxsize=64)
        def normal(k):
            if k not in piv:return {k:F.one}
            return decode(ledger.get("normal",k))
        def finish(status):
            e.b.r.check_pins(pins)
            require(file_hash(receipt)==REPORT_SHA and file_hash(witness)==WITNESS_SHA,"Report/witness changed")
            # Re-read input checkpoint digests, one at a time (original files never written).
            for path,expected in ((base,BASE_SHA),(delta,delta_sha)):
                envelope=load(path)
                require(digest(envelope["payload"])==envelope["sha256"]==expected,"Input checkpoint changed")
            out=dest/f"report_{time.time_ns()}.json"
            data={"status":status,"normal_done":ndone,"source_done":sdone,"total":N,"rules_checked":8 if ndone==N else 0,"rank_lower_bound":sdone,"exact_quotient_source_membership":sdone==N,"conditional_on_pinned_lower_and_symmetry":True,"structure":shape,"checkpoint":str(ck),"delta_payload_sha256":delta_sha,"input_report_sha256":REPORT_SHA,"witness_sha256":WITNESS_SHA,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"elapsed_s":time.monotonic()-st}
            tmp=out.with_suffix(".tmp")
            tmp.write_text(json.dumps(data,indent=2),encoding="utf-8");os.replace(tmp,out)
            emit("VP05_INDEPENDENT_AUDIT_REPORT",path=str(out),**data)
        for i in range(ndone,N):
            if time.monotonic()>=deadline:
                finish("VP05_INDEPENDENT_AUDIT_CHECKPOINT_NOT_PROOF");return
            k=keys[i]
            started=time.monotonic()
            r=pivot_normal(k,decode(list(piv[k].items())),normal)
            require(not set(r)&piv.keys(),"Nonfree quotient coordinate")
            ledger.put("normal",i,k,encode(r));ndone=i+1
            if ndone%25==0 or ndone in (1,N) or time.monotonic()-started>60:
                emit("VP05_INDEPENDENT_AUDIT_NORMAL",done=ndone,total=N,terms=len(r),row_s=time.monotonic()-started,elapsed_s=time.monotonic()-st)
        for k,row in rules.items():require(normal(k)==row,"Exact report normal mismatch")
        emit("VP05_INDEPENDENT_AUDIT_RULES",matched=8)
        @lru_cache(maxsize=128)
        def modular(k):
            return {tuple(h):v for h,v in ledger.get("source",k)}
        for i in range(sdone,N):
            if time.monotonic()>=deadline:
                finish("VP05_INDEPENDENT_AUDIT_CHECKPOINT_NOT_PROOF");return
            started=time.monotonic()
            node=nodes[i];s=sources[node["source"]]
            if s["id"]<0:
                require(s["symmetry_index"]==-s["id"]-1 and 0<=s["symmetry_index"]<len(sym),"Symmetry reference")
                raw=e.p.decode(sym[s["symmetry_index"]])
            else:
                k=tuple(s["seed"]);ij=tuple(s["derivative"])
                require(ij in kernel and e.f.cov.sector(k)&203==e.f.cov.sector(k),"IBP reference")
                raw=e.f.p.q.exact_row(k,kernel[ij],*ij)
            raw={k:sympy.sympify(v) for k,v in e.o.reduce_row(raw,lower).items()}
            exact={k:F.from_sympy(v) for k,v in raw.items()};exact={k:v for k,v in exact.items() if v}
            require(not project(exact,normal),"Original source quotient nonzero at index "+str(i))
            field={k:mod_value(v,point) for k,v in exact.items()}
            field={k:v for k,v in field.items() if v}
            mod=modular_rank_step(field,node,modular,order,prime)
            ledger.put("source",i,mkeys[i],[[list(k),v] for k,v in sorted(mod.items())]);sdone=i+1
            if sdone%25==0 or sdone in (1,N) or time.monotonic()-started>60:
                emit("VP05_INDEPENDENT_AUDIT_SOURCE",done=sdone,total=N,rank_lower_bound=sdone,row_s=time.monotonic()-started,elapsed_s=time.monotonic()-st)
        finish("VP05_INDEPENDENT_EIGHT_RULES_CONDITIONAL_EXACT_AUDIT_PASS")
    finally:
        ledger.close()

if __name__=="__main__":
    run()
