"""Accelerated, strictly exact independent audit; pinned read-only legacy migration."""
from examples.three_loop_stage5_vp05_203_independent_audit import (
    F, REPORT_SHA, BASE_SHA, BASE_FP, DELTA_FP, WITNESS_SHA, N,
    require, digest, file_hash, load, decode, encode, add_scaled,
    mod_value, modular_rank_step, structural, Ledger, table, emit,
)
from examples import three_loop_stage5_vp05_203_independent_audit as old_engine
from examples import three_loop_stage5_vp05_203_audit_fast_benchmark as fast
from functools import lru_cache
import hashlib,json,os,sqlite3,sys,time
from pathlib import Path
import sympy

OLD_FP="9188927defa09d469cd44a8f52913cef6c0a6c4f3fe15cc8135538bb6049f353"
EXPECTED_DELTA="772c8b2d8637891dc67654b420a65b3de43848f8793c49800cd2d1213c02b4cb"
OLD_COUNT=3059
EXTRA_MODULES={
    "examples.three_loop_stage5_vp05_203_independent_audit",
    "examples.three_loop_stage5_vp05_203_audit_profile",
    "examples.three_loop_stage5_vp05_203_audit_fast_benchmark",
}
GROUP_CAP=20000
# Conservative work-size proxy, not a mathematical truncation.
MONOMIAL_CAP=2_000_000

def grouped_project(row,normal,group_cap=GROUP_CAP,monomial_cap=MONOMIAL_CAP):
    result={};groups={};n_groups=0;work=0
    def flush():
        nonlocal n_groups,work
        for key,group in groups.items():
            v=fast.sum_groups(group)
            if v:add_scaled(result,{key:v},F.one)
        groups.clear();n_groups=0;work=0
    for k,c in row.items():
        for h,v in normal(k).items():
            # Flush before a new term if an accumulated chunk is large.
            if n_groups>=group_cap or work>=monomial_cap:flush()
            g=groups.setdefault(h,{})
            before=len(g);fast.add_product(g,c,v)
            n_groups+=len(g)-before
            work+=len(c.numer)*len(v.numer)+len(c.denom)*len(v.denom)
    flush()
    return result

def fast_pivot(key,row,normal):
    require(row.get(key)==F.one,"Nonunit exact pivot")
    return grouped_project({k:-v for k,v in row.items() if k!=key},normal)

def readonly(path):
    require(Path(path).is_file(),"Missing legacy audit checkpoint")
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)

def prefix_digest(db,keys,count):
    require(0<=count<=len(keys),"Migration count range")
    h=hashlib.sha256();n=0
    for i,k,payload,sha in db.execute("SELECT idx,key,payload,sha FROM rows WHERE phase='normal' AND idx<? ORDER BY idx",(count,)):
        require(i==n and k==json.dumps(keys[n]) and hashlib.sha256(payload.encode()).hexdigest()==sha,"Migration prefix/digest mismatch")
        h.update(json.dumps([i,k,sha],separators=(",",":")).encode()+b"\n")
        n+=1
    require(n==count,"Migration prefix length")
    return h.hexdigest()

def migrate(legacy,target,oldfp,newfp,keys,count):
    """No write access to legacy. New DB appears only after verified full copy."""
    require(legacy.resolve()!=target.resolve(),"Migration paths overlap")
    with __import__("contextlib").closing(readonly(legacy)) as src:
        src.execute("BEGIN")
        require(src.execute("SELECT fp FROM meta").fetchall()==[(oldfp,)],"Legacy fingerprint")
        require(src.execute("SELECT phase,count(*) FROM rows GROUP BY phase").fetchall()==[("normal",count)],"Legacy phase/count")
        sha=prefix_digest(src,keys,count)
        record=(oldfp,newfp,count,sha)
        if not target.exists():
            tmp=target.with_name(target.name+f".{time.time_ns()}.tmp")
            try:
                with __import__("contextlib").closing(sqlite3.connect(tmp)) as dest:
                    src.backup(dest)
                    require(prefix_digest(dest,keys,count)==sha,"Copied prefix mismatch")
                    with dest:
                        dest.execute("UPDATE meta SET fp=?",(newfp,))
                        dest.execute("CREATE TABLE migration (old_fp TEXT,new_fp TEXT,count INTEGER,prefix_sha TEXT)")
                        dest.execute("INSERT INTO migration VALUES (?,?,?,?)",record)
                require(not target.exists(),"Concurrent migration")
                os.rename(tmp,target)
            finally:
                if tmp.exists():tmp.unlink()
        with __import__("contextlib").closing(readonly(target)) as dest:
            require(dest.execute("SELECT fp FROM meta").fetchall()==[(newfp,)],"New checkpoint fingerprint")
            require(dest.execute("SELECT old_fp,new_fp,count,prefix_sha FROM migration").fetchall()==[record],"Migration receipt")
            require(prefix_digest(dest,keys,count)==sha,"Migrated prefix changed")
        src.rollback()
    return sha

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
    require(delta_sha==EXPECTED_DELTA and delta_sha==env["sha256"] and p["fingerprint"]==DELTA_FP and p["base_digest"]==BASE_SHA and p["done"]==N and p["active"] is None,"Final delta integrity")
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
    # Verify the original fingerprint independently, excluding only the new helpers.
    legacy_modules={k:v for k,v in module_hashes.items() if k not in EXTRA_MODULES}
    legacy_fp=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(old_engine.__file__),"modules":legacy_modules,"sympy":sympy.__version__})
    require(legacy_fp==OLD_FP,"Legacy input/code/environment fingerprint mismatch")
    legacy=root/"vp05_stage5_203_independent_audit"/("checkpoint_"+OLD_FP+".sqlite3")
    dest=root/"vp05_stage5_203_independent_audit_fast";dest.mkdir(exist_ok=True)
    ck=dest/("checkpoint_"+fingerprint+".sqlite3")
    require(not any(x!=ck for x in dest.glob("checkpoint_*.sqlite3")),"Existing fast checkpoint has another fingerprint; explicit migration required")
    keys=sorted(piv,key=order)
    prefix_sha=migrate(legacy,ck,OLD_FP,fingerprint,keys,OLD_COUNT)
    emit("VP05_INDEPENDENT_AUDIT_MIGRATION",old_checkpoint=str(legacy),new_checkpoint=str(ck),copied=OLD_COUNT,prefix_sha256=prefix_sha,legacy_read_only=True)
    ledger=Ledger(ck,fingerprint)
    try:
        ndone=ledger.count("normal",keys);sdone=ledger.count("source",mkeys)
        require(not sdone or ndone==N,"Source phase without quotient")
        emit("VP05_INDEPENDENT_AUDIT_START",normal_done=ndone,source_done=sdone,total=N,checkpoint=str(ck),elapsed_s=time.monotonic()-st)
        @lru_cache(maxsize=64)
        def normal(k):
            if k not in piv:return {k:F.one}
            return fast.fast_decode(ledger.get("normal",k))
        def finish(status):
            e.b.r.check_pins(pins)
            require(file_hash(receipt)==REPORT_SHA and file_hash(witness)==WITNESS_SHA,"Report/witness changed")
            # Re-read input checkpoint digests, one at a time (original files never written).
            for path,expected in ((base,BASE_SHA),(delta,delta_sha)):
                envelope=load(path)
                require(digest(envelope["payload"])==envelope["sha256"]==expected,"Input checkpoint changed")
            out=dest/f"report_{time.time_ns()}.json"
            data={"status":status,"normal_done":ndone,"source_done":sdone,"total":N,"rules_checked":8 if ndone==N else 0,"rank_lower_bound":sdone,"exact_quotient_source_membership":sdone==N,"conditional_on_pinned_lower_and_symmetry":True,"structure":shape,"algorithm":"direct_polynomial_grouped_sum_bounded","migrated_prefix":OLD_COUNT,"migrated_prefix_sha256":prefix_sha,"checkpoint":str(ck),"delta_payload_sha256":delta_sha,"input_report_sha256":REPORT_SHA,"witness_sha256":WITNESS_SHA,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"elapsed_s":time.monotonic()-st}
            tmp=out.with_suffix(".tmp")
            tmp.write_text(json.dumps(data,indent=2),encoding="utf-8");os.replace(tmp,out)
            emit("VP05_INDEPENDENT_AUDIT_REPORT",path=str(out),**data)
        if ndone==OLD_COUNT:
            # Verify the bounded production path against the migrated reference.
            k=keys[OLD_COUNT-1];t=time.monotonic()
            checked=fast_pivot(k,fast.fast_decode(list(piv[k].items())),normal)
            require(checked==decode(ledger.get("normal",k)),"Fast production path reference mismatch")
            emit("VP05_INDEPENDENT_AUDIT_FAST_REFERENCE",done=OLD_COUNT,terms=len(checked),elapsed_s=time.monotonic()-t,exact_match=True)
        for i in range(ndone,N):
            if time.monotonic()>=deadline:
                finish("VP05_INDEPENDENT_AUDIT_CHECKPOINT_NOT_PROOF");return
            k=keys[i]
            started=time.monotonic()
            r=fast_pivot(k,fast.fast_decode(list(piv[k].items())),normal)
            require(not set(r)&piv.keys(),"Nonfree quotient coordinate")
            ledger.put("normal",i,k,encode(r));ndone=i+1
            if ndone%25==0 or ndone in (OLD_COUNT+1,N) or time.monotonic()-started>60:
                emit("VP05_INDEPENDENT_AUDIT_NORMAL",done=ndone,total=N,terms=len(r),row_s=time.monotonic()-started,elapsed_s=time.monotonic()-st)
        for k,row in rules.items():require(decode(ledger.get("normal",k))==row,"Exact report normal mismatch")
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
            require(not grouped_project(exact,normal),"Original source quotient nonzero at index "+str(i))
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

