"""Source-only independent audit after complete FLINT normal forms.

Historical finite-field point order is (prime,z,d). Exact projection is
unchanged. The completed normal ledger remains frozen and read-only; a new
ledger contains ONLY corrected source/rank records, committed per row.
"""
import hashlib,json,os,sys,time
from pathlib import Path
from contextlib import closing
from functools import lru_cache
import sympy
from examples import three_loop_stage5_vp05_203_independent_audit as old_engine
from examples import three_loop_stage5_vp05_203_independent_audit_fast as fast_engine
from examples import three_loop_stage5_vp05_203_audit_flint_benchmark as pilot
from examples import three_loop_stage5_vp05_203_independent_audit_flint as completed
from examples.three_loop_stage5_vp05_203_independent_audit import (
    F,REPORT_SHA,BASE_SHA,BASE_FP,DELTA_FP,WITNESS_SHA,N,
    require,digest,file_hash,load,decode,mod_value,modular_rank_step,structural,table,emit,Ledger)
EXPECTED_DELTA=pilot.DELTA_SHA
RETRY_FP="30c74cf7901af8f5a974fb141ccb6ebea744488dd941a7183ed03880c4b6c126"
PREFIX="c7c5608246da121e0a139f6377142ce5c7281570442c76c3c7efbfff883d4a7e"
OLD_SOURCE_COUNT=51

def historical_mod_value(value,point):
    """Translate original (p,z,d) into independent evaluator's (p,d,z)."""
    prime,z,d=point
    return mod_value(value,(prime,d,z))

def source_digest(db,keys,count):
    h=hashlib.sha256();n=0
    for i,k,payload,sha in db.execute("SELECT idx,key,payload,sha FROM rows WHERE phase='source' ORDER BY idx"):
        require(i==n and i<len(keys) and k==json.dumps(keys[i]) and hashlib.sha256(payload.encode()).hexdigest()==sha,"Original source checkpoint checksum/key")
        h.update(json.dumps([i,k,sha],separators=(",",":")).encode()+b"\n");n+=1
    require(n==count,"Original source snapshot changed")
    return h.hexdigest()

def verify_frozen(db,keys,mkeys,total=N,old_source_count=OLD_SOURCE_COUNT,
                  retry_fp=RETRY_FP,prefix=PREFIX,old_count=3340,fast_fp=pilot.FP):
    require(db.execute("SELECT fp FROM meta").fetchall()==[(retry_fp,)],"Completed normal ledger fingerprint")
    require(db.execute("SELECT phase,count(*) FROM rows GROUP BY phase").fetchall()==[("normal",total),("source",old_source_count)],"Completed normal/source snapshot count")
    require(db.execute("SELECT old_fp,new_fp,count,prefix_sha FROM flint_migration").fetchall()==[(fast_fp,retry_fp,old_count,prefix)],"FLINT migration receipt")
    require(fast_engine.prefix_digest(db,keys,old_count)==prefix,"Original migrated prefix")
    normal_sha=fast_engine.prefix_digest(db,keys,total)
    prior_sha=source_digest(db,mkeys,old_source_count)
    return normal_sha,prior_sha

def run():
    # Host-specific dependencies are imported only for production data.
    from examples import three_loop_stage5_vp05_203_coupled_exact as e
    sys.setrecursionlimit(20000)
    st=time.monotonic(); deadline=st+43000
    a=completed.native_preflight()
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
    # Reconstruct exactly the already successful retry1 fingerprint. Its own
    # production module was __main__, so exclude the newly named import only.
    modules={name:file_hash(mod.__file__) for name,mod in sorted(sys.modules.items()) if name.startswith(("examples.","qedcalc.")) and getattr(mod,"__file__",None) and str(mod.__file__).endswith(".py")}
    retry_modules={k:v for k,v in modules.items() if k!=completed.__name__}
    retry_fp=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(completed.__file__),"modules":retry_modules,"sympy":sympy.__version__,"flint":a.version,"ground":"python","fast_fp":pilot.FP})
    require(retry_fp==RETRY_FP,"Completed retry1 code/input fingerprint mismatch")
    keys=sorted(piv,key=order)
    frozen=root/"vp05_stage5_203_independent_audit_flint_retry1"/("checkpoint_"+RETRY_FP+".sqlite3")
    with closing(fast_engine.readonly(frozen)) as db:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        normal_sha,prior_sha=verify_frozen(db,keys,mkeys)
        def saved(k):
            rec=db.execute("SELECT payload,sha FROM rows WHERE phase='normal' AND key=?",(json.dumps(k),)).fetchone()
            require(rec is not None and hashlib.sha256(rec[0].encode()).hexdigest()==rec[1],"Frozen normal row checksum")
            return json.loads(rec[0])
        for k,row in rules.items():require(decode(saved(k))==row,"Exact report normal mismatch")
        emit("VP05_SOURCE_FROZEN_NORMAL",normal_done=N,rules_matched=8,prior_source_done=OLD_SOURCE_COUNT,prior_source_reused=False,normal_prefix_sha256=normal_sha,prior_source_sha256=prior_sha,read_only=True,checkpoint=str(frozen))
        emit("VP05_SOURCE_FIELD_POINT",point=point,point_order=["prime","z","d"],d=point[2],z=point[1])
        dest=root/"vp05_stage5_203_independent_audit_source_corrected";dest.mkdir(exist_ok=True)
        fp=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(__file__),"modules":modules,"sympy":sympy.__version__,"flint":a.version,"ground":"python","retry_fp":RETRY_FP,"normal_prefix_sha256":normal_sha,"prior_source_sha256":prior_sha,"point":point,"point_order":"prime,z,d"})
        ck=dest/("checkpoint_"+fp+".sqlite3")
        require(not any(x!=ck for x in dest.glob("checkpoint_*.sqlite3")),"Existing corrected source checkpoint fingerprint changed; do not reset")
        ledger=Ledger(ck,fp)
        try:
            require(not ledger.db.execute("SELECT 1 FROM rows WHERE phase!='source' LIMIT 1").fetchone(),"Unexpected corrected ledger phase")
            sdone=ledger.count("source",mkeys)
            emit("VP05_SOURCE_CORRECTED_START",normal_done=N,source_done=sdone,total=N,checkpoint=str(ck),elapsed_s=time.monotonic()-st)
            @lru_cache(maxsize=64)
            def normal(k):
                if k not in piv:return {k:(a.one,a.one)}
                return a.decode(saved(k))
            @lru_cache(maxsize=128)
            def modular(k):
                return {tuple(h):v for h,v in ledger.get("source",k)}
            def finish(status):
                e.b.r.check_pins(pins)
                require(file_hash(receipt)==REPORT_SHA and file_hash(witness)==WITNESS_SHA,"Report/witness changed")
                for path,expected in ((base,BASE_SHA),(delta,delta_sha)):
                    envelope=load(path)
                    require(digest(envelope["payload"])==envelope["sha256"]==expected,"Input checkpoint changed")
                require(verify_frozen(db,keys,mkeys)==(normal_sha,prior_sha),"Frozen snapshot changed")
                require(ledger.count("source",mkeys)==sdone,"Corrected source checkpoint count")
                out=dest/f"report_{time.time_ns()}.json"
                result={"status":status,"normal_done":N,"source_done":sdone,"total":N,"rules_checked":8,"rank_lower_bound":sdone,"exact_quotient_source_membership":sdone==N,"conditional_on_pinned_lower_and_symmetry":True,"structure":shape,"algorithm":"flint_source_projection_corrected_witness_point","point":point,"point_order":["prime","z","d"],"flint_version":a.version,"normal_checkpoint":str(frozen),"normal_checkpoint_fingerprint":RETRY_FP,"normal_prefix_sha256":normal_sha,"prior_source_done":OLD_SOURCE_COUNT,"prior_source_reused":False,"checkpoint":str(ck),"delta_payload_sha256":delta_sha,"input_report_sha256":REPORT_SHA,"witness_sha256":WITNESS_SHA,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"elapsed_s":time.monotonic()-st}
                tmp=out.with_suffix(".tmp");tmp.write_text(json.dumps(result,indent=2),encoding="utf-8");os.replace(tmp,out)
                emit("VP05_INDEPENDENT_AUDIT_REPORT",path=str(out),**result)
            for i in range(sdone,N):
                if time.monotonic()>=deadline:
                    finish("VP05_INDEPENDENT_AUDIT_CHECKPOINT_NOT_PROOF");return
                started=time.monotonic();node=nodes[i];s=sources[node["source"]]
                if s["id"]<0:
                    require(s["symmetry_index"]==-s["id"]-1 and 0<=s["symmetry_index"]<len(sym),"Symmetry reference")
                    raw=e.p.decode(sym[s["symmetry_index"]])
                else:
                    k=tuple(s["seed"]);ij=tuple(s["derivative"])
                    require(ij in kernel and e.f.cov.sector(k)&203==e.f.cov.sector(k),"IBP reference")
                    raw=e.f.p.q.exact_row(k,kernel[ij],*ij)
                reduced=e.o.reduce_row(raw,lower)
                exact={k:F.from_sympy(sympy.sympify(v)) for k,v in reduced.items()};exact={k:v for k,v in exact.items() if v}
                require(not a.project({k:a.native(v) for k,v in exact.items()},normal),"Original source quotient nonzero at index "+str(i))
                field={k:historical_mod_value(v,point) for k,v in exact.items()}
                field={k:v for k,v in field.items() if v}
                # Independent historical specialization check at every affected
                # prefix row (including 52), and periodic checks thereafter.
                if i<52 or i%500==0:
                    historical={k:int(v)%prime for k,v in e.f.p.field_row(reduced,point).items() if int(v)%prime}
                    require(field==historical,"Independent historical field evaluation mismatch at index "+str(i))
                mod=modular_rank_step(field,node,modular,order,prime)
                ledger.put("source",i,mkeys[i],[[list(k),v] for k,v in sorted(mod.items())]);sdone=i+1
                if sdone in (1,52,N) or sdone%25==0 or time.monotonic()-started>60:
                    emit("VP05_INDEPENDENT_AUDIT_SOURCE",done=sdone,total=N,rank_lower_bound=sdone,row_s=time.monotonic()-started,elapsed_s=time.monotonic()-st)
            finish("VP05_INDEPENDENT_EIGHT_RULES_CONDITIONAL_EXACT_AUDIT_PASS")
        finally:ledger.close()
        db.rollback()

if __name__=="__main__":run()
