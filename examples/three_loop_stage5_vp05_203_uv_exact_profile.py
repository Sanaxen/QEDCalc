"""Bounded read-only diagnosis of the first unfinished UV exact source.
No production row, report or checkpoint is written. All setup/pins match the
original exact engine; keep the original file unchanged for its fingerprint.
"""
import hashlib,json,sqlite3,sys,time
from pathlib import Path
from functools import lru_cache
from examples import three_loop_stage5_vp05_203_uv_exact_flint as engine
from examples.three_loop_stage5_vp05_203_uv_exact_flint import (
    UV_SHA,PASS_SHA,PASS,BASE_SHA,BASE_FP,DELTA_FP,WITNESS_SHA,REPORT_SHA,
    EXPECTED_DELTA,N,require,digest,file_hash,load,table,index,CUT_SHA,FOCUS_SHA,
    FREE,F,emit,native_preflight,remaining_sources,unpack,eliminate_step,normalize,pack)

def shape(pair):
    def info(p):
        try:return {"terms":len(p),"degrees":[int(v) for v in p.degrees()]}
        except (AttributeError,TypeError,ValueError):return {"terms":None}
    return [info(p) for p in pair]

def trace_call(name,fn,*args,**fields):
    emit("VP05_UV_PROFILE_OP_BEGIN",op=name,**fields)
    t=time.monotonic()
    ans=fn(*args)
    emit("VP05_UV_PROFILE_OP_END",op=name,seconds=time.monotonic()-t,**fields)
    return ans

def run(unit=False):
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    g,f,o,ea,b,j,p,sp=w.g,w.f,w.o,w.a,w.b,w.j,w.p,w.sp
    sys.setrecursionlimit(20000)
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    start=time.monotonic();deadline=start+285
    a=native_preflight()
    if unit:
        from examples.three_loop_stage5_vp05_203_uv_unit_arithmetic import install,canonical,row_bits
        install(a)
        emit("VP05_UV_PROFILE_MODE",method="unit_normalized",read_only=True)
    root=Path("output")
    uvpath=root/"vp05_stage5_203_uv_witness"/"report_1797659582865180900.json"
    oldpath=root/"vp05_stage5_203_coupled_witness"/"report_1797119066104011500.json"
    receipt=root/"vp05_stage5_203_independent_audit_source_corrected"/"report_1797639645554614300.json"
    hybrid=root/"vp05_stage5_203_hybrid"/"report_1797465071764375600.json"
    cutpath=root/"vp05_stage5_203_uv_certificate_cut"/"report_1797660950044524500.json"
    focuspath=root/"vp05_stage5_203_uv_focus"/"report_1797648057679603200.json"
    for path,sha in ((uvpath,UV_SHA),(oldpath,WITNESS_SHA),(receipt,PASS_SHA),(hybrid,REPORT_SHA),(cutpath,CUT_SHA),(focuspath,FOCUS_SHA)):
        require(file_hash(path)==sha,"Input pin "+str(path))
    uv=load(uvpath);oldw=load(oldpath);proof=load(receipt);cut=load(cutpath);focus=load(focuspath)
    require(proof["status"]==PASS and all(proof[k]==N for k in ("normal_done","source_done","total","rank_lower_bound")) and proof["exact_quotient_source_membership"] and proof["conditional_on_pinned_lower_and_symmetry"] and proof["input_report_sha256"]==REPORT_SHA and proof["witness_sha256"]==WITNESS_SHA and proof["delta_payload_sha256"]==EXPECTED_DELTA,"Old exact proof")
    require(cut["status"]=="VP05_UV_CERTIFICATE_CUT_NOT_PROOF" and cut["source_witness_sha256"]==UV_SHA and cut["prior_proof_sha256"]==PASS_SHA and cut["prior_exact_base_sha256"]==BASE_SHA and cut["prior_exact_delta_sha256"]==EXPECTED_DELTA,"Cut pin")
    require(uv["status"]=="VP05_UV_WITNESS_NOT_PROOF" and uv["source_count"]==30230 and uv["all_replayed_pivots_match"] and uv["audit_normals_match"] and focus["status"]=="VP05_UV_FOCUSED_MODULAR_NOT_PROOF","Witness scope")
    masters={tuple(k) for k in uv["masters"]};targets={tuple(x["target"]) for x in oldw["targets"]}|FREE
    require(len(masters)==63 and masters=={tuple(k) for k in oldw["masters"]} and {tuple(k) for k in oldw["free_targets"]}==FREE and len(targets)==10 and not masters&targets and {tuple(x["target"]) for x in uv["targets"]}==FREE,"Scope")
    pins=dict(cut["evidence"]);pins.update({str(cutpath):CUT_SHA,str(focuspath):FOCUS_SHA})
    require(all(pins.get(k)==v for k,v in oldw["evidence"].items()),"Prior evidence mismatch")
    b.r.check_pins(pins)
    old,osrc=index(oldw);new,nsrc=index(uv)
    raw={tuple(k) for k in cut["raw_keys"]};reused={tuple(k) for k in cut["reused_keys"]}
    require(len(raw)==len(cut["raw_keys"])==22616 and len(reused)==len(cut["reused_keys"])==7474 and len(set(new)-(raw|reused))==140,"Cut keys")
    sources=remaining_sources(old,new,osrc,nsrc,raw,reused)
    require(len(old)==N and len(sources)==22413,"New exact sources")
    del uv,oldw,old,new,osrc,nsrc,cut,raw,reused
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    base=root/"vp05_stage5_203_coupled_exact"/("checkpoint_"+BASE_FP+".json")
    delta=root/"vp05_stage5_203_hybrid"/("checkpoint_"+DELTA_FP+".json")
    env=load(base);s=env["payload"]
    require(digest(s)==env["sha256"]==BASE_SHA and s["fingerprint"]==BASE_FP and s["done"]==7209,"Base exact pin")
    exact=table(s["pivots"]);del env,s
    env=load(delta);s=env["payload"]
    require(digest(s)==env["sha256"]==EXPECTED_DELTA and s["fingerprint"]==DELTA_FP and s["base_digest"]==BASE_SHA and s["done"]==N and s["active"] is None,"Delta exact pin")
    added=table(s["added"]);require(len(exact)==7209 and len(added)==608 and not exact.keys()&added.keys(),"Prior exact inventory")
    exact.update(added);del env,s,added
    require(set(exact)&targets==targets-FREE and all(k not in masters and r.get(k)=="1" and all(h==k or order(h)<order(k) for h in r) for k,r in exact.items()),"Prior triangularity")
    src=load(g.SOURCE);boundary=load(j.s.lower.SOURCE)
    require(file_hash(g.SOURCE)==g.SHA and file_hash(g.RECEIPT)==g.RECEIPT_SHA and file_hash(j.s.lower.SOURCE)==j.s.lower.SHA,"Lower/symmetry pins")
    require(masters=={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]},"Boundary scope")
    lower={}
    def add(k,r):
        require(set(r)<=masters,"Lower support")
        if k in masters:
            q={k:sp.S.One};ea.add(q,r,-1);require(not q,"Protected identity");return
        if k in lower:o.s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    for x in src["exact_rules"]:add(tuple(x["target"]),p.decode(x["row"]))
    for k,v in src["auxiliary_exact_rules"]:add(tuple(k),p.decode(v))
    oldreport=o.e.joint.pa.ROOT/"report_1796816194363796400.json"
    require(str(oldreport) in pins,"Parent pin")
    for k,v in b.v.load(oldreport)["integrated_rules"]:add(tuple(k),o.e.joint.pa.s.lower.decode(v))
    kernel=ea.old.build_kernel(ea.old.build_family_spec("VP05_full").propagators)
    require(ea.old.digest(kernel)==ea.f.e.b.c.PIN,"Kernel")
    sym=b.v.load(g.RECEIPT)["equations"]
    def source_row(s):
        if s["id"]<0:
            i=s["symmetry_index"];require(i==-s["id"]-1 and 0<=i<len(sym),"Symmetry ref")
            raw=p.decode(sym[i])
        else:
            k=tuple(s["seed"]);ij=tuple(s["derivative"])
            require(len(k)==12 and ij in kernel and f.cov.sector(k)&203==f.cov.sector(k),"IBP ref")
            raw=trace_call("raw_ibp",f.p.q.exact_row,k,kernel[ij],*ij,seed=k,derivative=ij)
        result={}
        reduced=trace_call("lower_reduce",o.reduce_row,raw,lower,terms=len(raw))
        for k,v in reduced.items():
            c=trace_call("field_convert",lambda value:F.from_sympy(sp.sympify(value)),v,key=k)
            if c:result[k]=trace_call("native_convert",a.native,c,key=k)
        return result
    dest=root/"vp05_stage5_203_uv_exact_flint"
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native_module
    from examples import three_loop_stage5_vp05_203_audit_flint_benchmark as arithmetic_module
    from examples import three_loop_stage5_vp05_203_uv_certificate_cut as cut_module
    helpers={m.__name__:file_hash(m.__file__) for m in (native_module,arithmetic_module,cut_module,w)}
    fp=digest({"helpers":helpers,"cut":CUT_SHA,"proof":PASS_SHA,"witness":UV_SHA,"focus":FOCUS_SHA,"prior_base":BASE_SHA,"prior_delta":EXPECTED_DELTA,"sources":sources,"code":file_hash(engine.__file__),"flint":a.version,"sympy":sp.__version__})
    path=dest/("checkpoint_"+fp+".sqlite3")
    require(path.is_file(),"Existing UV exact checkpoint required")
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        m=db.execute("SELECT fp,done FROM meta WHERE id=1").fetchone()
        require(m is not None and m[0]==fp and 150<=m[1]<len(sources),"Exact ledger fingerprint/count")
        done=m[1]
        finished=db.execute("SELECT idx,key FROM finished ORDER BY idx").fetchall()
        require(len(finished)==done and all(i==idx for i,(idx,k) in enumerate(finished)),"Exact source prefix")
        keys={}
        for idx,k,blob,sha in db.execute("SELECT idx,key,payload,sha FROM pivots ORDER BY idx"):
            require(0<=idx<done and finished[idx][1]==k and hashlib.sha256(blob).hexdigest()==sha,"Exact pivot checksum/index")
            key=tuple(json.loads(k))
            require(key not in exact and key not in masters and key not in keys,"Pivot key scope")
            keys[key]=idx
        require(len(keys)==sum(k is not None for _,k in finished),"Pivot prefix inventory")
        active=db.execute("SELECT idx,steps,payload,sha FROM active WHERE id=1").fetchone()
        require(active is None or active[0]==done,"Active row index")
        emit("VP05_UV_PROFILE_BEGIN",done=done,total=len(sources),source=sources[done],
             active_steps=active[1] if active else None,checkpoint=str(path),read_only=True)
        @lru_cache(maxsize=32)
        def pivot(k):
            if k in exact:
                r=trace_call("decode_old",a.decode,list(exact[k].items()),key=k,terms=len(exact[k]))
            else:
                blob,sha=db.execute("SELECT payload,sha FROM pivots WHERE idx=?",(keys[k],)).fetchone()
                r=trace_call("decode_new",unpack,a,blob,sha,key=k,bytes=len(blob))
            if unit:r={h:canonical(a,c) for h,c in r.items()}
            require(k in r and r[k][0]==r[k][1] and all(h==k or order(h)<order(k) for h in r),"Decoded pivot structure")
            return r
        if active:
            row=trace_call("decode_active",unpack,a,active[2],active[3],bytes=len(active[2]))
            steps=active[1]
        else:
            row=trace_call("source_row",source_row,sources[done],source_id=sources[done]["id"])
            steps=0
        if unit:row={h:canonical(a,c) for h,c in row.items()}
        emit("VP05_UV_PROFILE_ROW",terms=len(row),steps=steps)
        # Instrument the exact same backend methods, with per-coefficient
        # boundaries so a long native call has a visible last-start marker.
        def wrap(name):
            original=getattr(a,name)
            def call(x,y):
                if time.monotonic()>=deadline:raise TimeoutError("Profile time ceiling")
                return trace_call(name,original,x,y,lhs=shape(x),rhs=shape(y))
            setattr(a,name,call)
        for name in ("multiply","add"):wrap(name)
        while row:
            k=max(row,key=order)
            if k in masters:
                emit("VP05_UV_PROFILE_PROTECTED",key=k,terms=len(row));return
            if k not in exact and k not in keys:break
            emit("VP05_UV_PROFILE_STEP",step=steps,key=k,row_terms=len(row),old_pivot=k in exact,
                 coefficient_bits=row_bits(row) if unit else None)
            r=pivot(k)
            emit("VP05_UV_PROFILE_PIVOT",key=k,terms=len(r))
            trace_call("eliminate",eliminate_step,a,row,k,r,step=steps)
            steps+=1
        lead=max(row,key=order) if row else None
        if lead is not None:
            row=trace_call("normalize",normalize,a,row,lead,key=lead,terms=len(row))
        blob,sha=trace_call("pack",pack,row,terms=len(row))
        emit("VP05_UV_PROFILE_RESULT",status="DIAGNOSTIC_ONLY_NOT_PROOF",done=done,
             steps=steps,terms=len(row),packed_bytes=len(blob),read_only=True)
    finally:db.close()

if __name__=="__main__":
    run("--unit" in sys.argv[1:])
