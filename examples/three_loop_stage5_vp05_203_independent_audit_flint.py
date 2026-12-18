"""FLINT exact independent audit. Preserve frozen fast ledger and all proof gates."""
from examples.three_loop_stage5_vp05_203_independent_audit import (
    F, REPORT_SHA, BASE_SHA, BASE_FP, DELTA_FP, WITNESS_SHA, N,
    require, digest, file_hash, load, decode, encode,
    mod_value, modular_rank_step, structural, Ledger, table, emit,
)
from examples import three_loop_stage5_vp05_203_independent_audit as old_engine
from examples import three_loop_stage5_vp05_203_independent_audit_fast as fast_engine
from examples import three_loop_stage5_vp05_203_audit_flint_benchmark as pilot
from functools import lru_cache
from contextlib import closing
import os,sqlite3,sys,time
from pathlib import Path
import sympy

FAST_FP=pilot.FP
MIN_FAST_COUNT=3340
FAILED_FP="231c19715b2e13a8dbb96df2f36762ab1fd0b8345be8e377ea6b736cafbbb883"
FAILED_PREFIX="c7c5608246da121e0a139f6377142ce5c7281570442c76c3c7efbfff883d4a7e"
ORIGINAL_PREFIX="14a8aee6bbece3626721cd8a1315e5854370c66b68d24fa7b8dc696ca621deff"
EXPECTED_DELTA=pilot.DELTA_SHA
NEW_HELPERS={fast_engine.__name__,pilot.__name__}

def migrate_fast(src_path,dst_path,newfp,keys,minimum=MIN_FAST_COUNT,
                 oldfp=fast_engine.OLD_FP,fastfp=FAST_FP,
                 old_count=fast_engine.OLD_COUNT,old_prefix=ORIGINAL_PREFIX):
    """Copy verified committed prefix, preserving both source DB and its receipt."""
    require(src_path.resolve()!=dst_path.resolve(),"Migration paths overlap")
    with closing(fast_engine.readonly(src_path)) as src:
        src.execute("BEGIN")
        require(src.execute("SELECT fp FROM meta").fetchall()==[(fastfp,)],"Fast ledger fingerprint")
        phases=src.execute("SELECT phase,count(*) FROM rows GROUP BY phase").fetchall()
        require(len(phases)==1 and phases[0][0]=="normal","Expected frozen fast normal-only checkpoint")
        count=phases[0][1]
        require(minimum<=count<=len(keys),"Fast checkpoint count below saved progress or invalid")
        prior=(oldfp,fastfp,old_count,old_prefix)
        require(src.execute("SELECT old_fp,new_fp,count,prefix_sha FROM migration").fetchall()==[prior],"Prior migration receipt")
        require(fast_engine.prefix_digest(src,keys,old_count)==old_prefix,"Prior migration prefix changed")
        sha=fast_engine.prefix_digest(src,keys,count)
        record=(fastfp,newfp,count,sha)
        if not dst_path.exists():
            tmp=dst_path.with_name(dst_path.name+f".{time.time_ns()}.tmp")
            try:
                with closing(sqlite3.connect(tmp)) as dst:
                    src.backup(dst)
                    require(fast_engine.prefix_digest(dst,keys,count)==sha,"Copied FLINT prefix mismatch")
                    with dst:
                        dst.execute("UPDATE meta SET fp=?",(newfp,))
                        dst.execute("CREATE TABLE flint_migration (old_fp TEXT,new_fp TEXT,count INTEGER,prefix_sha TEXT)")
                        dst.execute("INSERT INTO flint_migration VALUES (?,?,?,?)",record)
                require(not dst_path.exists(),"Concurrent migration")
                os.rename(tmp,dst_path)
            finally:
                if tmp.exists():tmp.unlink()
        with closing(fast_engine.readonly(dst_path)) as dst:
            require(dst.execute("SELECT fp FROM meta").fetchall()==[(newfp,)],"FLINT ledger fingerprint")
            require(dst.execute("SELECT old_fp,new_fp,count,prefix_sha FROM migration").fetchall()==[prior],"Copied prior migration receipt")
            require(dst.execute("SELECT old_fp,new_fp,count,prefix_sha FROM flint_migration").fetchall()==[record],"FLINT migration receipt (fast source must stay frozen)")
            require(fast_engine.prefix_digest(dst,keys,count)==sha,"FLINT migrated prefix changed")
        src.rollback()
    return count,sha

def native_pivot(a,key,row,normal):
    p=row[key];require(p[0]==p[1],"Nonunit exact pivot")
    return a.project({k:(-v[0],v[1]) for k,v in row.items() if k!=key},normal)

def canonical_row(a,row):
    # Preserve the existing, independently decodable QQ(d,z) checkpoint format.
    return encode({k:a.sympy(v) for k,v in row.items()})

def exact_exponents(k):
    # Some python-flint exponent objects compare equal to int but SymPy
    # sympify converts them to Float. Explicitly construct builtin integers.
    ans=tuple(int(e) for e in k)
    require(len(ans)==2 and all(i>=0 and i==e for i,e in zip(ans,k)),"Nonintegral native exponent")
    return ans

class CanonicalNative(pilot.Native):
    def sympy(self,x):
        def conv(p):
            return pilot.fast.R.from_dict({exact_exponents(k):old_engine.QQ(int(v.numerator),int(v.denominator)) for k,v in p.to_dict().items()})
        return F.field.new(conv(x[0]),conv(x[1]))

def check_failed_snapshot(path,keys,expected_count=MIN_FAST_COUNT,
                          expected_fp=FAILED_FP,expected_prefix=FAILED_PREFIX,
                          fastfp=FAST_FP):
    # The first FLINT instance stopped before appending any new rows.
    # Refuse recovery if that premise is no longer true.
    with closing(fast_engine.readonly(path)) as db:
        db.execute("BEGIN")
        require(db.execute("SELECT fp FROM meta").fetchall()==[(expected_fp,)],"Failed instance fingerprint")
        require(db.execute("SELECT phase,count(*) FROM rows GROUP BY phase").fetchall()==[("normal",expected_count)],"Failed instance has new progress; stop")
        record=(fastfp,expected_fp,expected_count,expected_prefix)
        require(db.execute("SELECT old_fp,new_fp,count,prefix_sha FROM flint_migration").fetchall()==[record],"Failed instance migration receipt")
        require(fast_engine.prefix_digest(db,keys,expected_count)==expected_prefix,"Failed instance prefix changed")
        db.rollback()
    return expected_prefix

def native_preflight():
    # Use the original environment for project imports, adding only the isolated
    # wheel directory at the end of sys.path; never install into .venv.
    site=Path(os.environ["VP05_FLINT_SITE"]).resolve()
    require(site.is_dir(),"Missing isolated FLINT site-packages")
    require(os.environ.get("SYMPY_GROUND_TYPES")=="python","Require Python SymPy ground types")
    sys.path.append(str(site))
    a=CanonicalNative()
    import flint
    require(Path(flint.__file__).resolve().is_relative_to(site),"Unexpected FLINT installation")
    require(a.version=="0.8.0" and sympy.__version__=="1.14.0","Unexpected engine versions")
    pilot.test_arithmetic(a,a.native,a.sympy)
    # Exact coefficient roundtrip through the actual persisted text schema,
    # not only fraction-object equality. Noninteger exponents must fail here.
    want={(1,):old_engine.parse("(2*d**8*z**3-d**3*z+1)/(3*d**4*z+d**2+1)")}
    row={k:a.native(v) for k,v in want.items()}
    require(decode(canonical_row(a,row))==want,"FLINT canonical text roundtrip")
    emit("VP05_FLINT_SMOKE",status="PASS",flint=a.version,sympy=sympy.__version__)
    return a

def run():
    # Host-specific dependencies are imported only for production data.
    from examples import three_loop_stage5_vp05_203_coupled_exact as e
    sys.setrecursionlimit(20000)
    st=time.monotonic(); deadline=st+43000
    a=native_preflight()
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
    # Reconstruct FAST fingerprint exactly: the prior __main__ module was not
    # in its own module map; these are precisely the two new named imports.
    fast_modules={k:v for k,v in module_hashes.items() if k not in NEW_HELPERS}
    fast_fp=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(fast_engine.__file__),"modules":fast_modules,"sympy":sympy.__version__})
    require(fast_fp==FAST_FP,"Fast input/code/environment fingerprint mismatch")
    legacy_modules={k:v for k,v in fast_modules.items() if k not in fast_engine.EXTRA_MODULES}
    legacy_fp=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(old_engine.__file__),"modules":legacy_modules,"sympy":sympy.__version__})
    require(legacy_fp==fast_engine.OLD_FP,"Original input/code/environment fingerprint mismatch")
    fingerprint=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(__file__),"modules":module_hashes,"sympy":sympy.__version__,"flint":a.version,"ground":"python","fast_fp":FAST_FP})
    legacy=root/"vp05_stage5_203_independent_audit_fast"/("checkpoint_"+FAST_FP+".sqlite3")
    dest=root/"vp05_stage5_203_independent_audit_flint_retry1";dest.mkdir(exist_ok=True)
    ck=dest/("checkpoint_"+fingerprint+".sqlite3")
    require(not any(x!=ck for x in dest.glob("checkpoint_*.sqlite3")),"Existing FLINT checkpoint has another fingerprint; explicit migration required")
    keys=sorted(piv,key=order)
    failed=root/"vp05_stage5_203_independent_audit_flint"/("checkpoint_"+FAILED_FP+".sqlite3")
    check_failed_snapshot(failed,keys)
    emit("VP05_FLINT_FAILED_SNAPSHOT",count=MIN_FAST_COUNT,prefix_sha256=FAILED_PREFIX,read_only=True)
    copied,prefix_sha=migrate_fast(legacy,ck,fingerprint,keys)
    require(copied==MIN_FAST_COUNT and prefix_sha==FAILED_PREFIX,"Unexpected frozen fast progress")
    emit("VP05_FLINT_MIGRATION",old_checkpoint=str(legacy),new_checkpoint=str(ck),copied=copied,prefix_sha256=prefix_sha,legacy_read_only=True)
    ledger=Ledger(ck,fingerprint)
    try:
        ndone=ledger.count("normal",keys);sdone=ledger.count("source",mkeys)
        require(not sdone or ndone==N,"Source phase without quotient")
        emit("VP05_INDEPENDENT_AUDIT_START",normal_done=ndone,source_done=sdone,total=N,checkpoint=str(ck),elapsed_s=time.monotonic()-st)
        @lru_cache(maxsize=64)
        def normal(k):
            if k not in piv:return {k:(a.one,a.one)}
            return a.decode(ledger.get("normal",k))
        def finish(status):
            e.b.r.check_pins(pins)
            require(file_hash(receipt)==REPORT_SHA and file_hash(witness)==WITNESS_SHA,"Report/witness changed")
            # Re-read input checkpoint digests, one at a time (original files never written).
            for path,expected in ((base,BASE_SHA),(delta,delta_sha)):
                envelope=load(path)
                require(digest(envelope["payload"])==envelope["sha256"]==expected,"Input checkpoint changed")
            out=dest/f"report_{time.time_ns()}.json"
            data={"status":status,"normal_done":ndone,"source_done":sdone,"total":N,"rules_checked":8 if ndone==N else 0,"rank_lower_bound":sdone,"exact_quotient_source_membership":sdone==N,"conditional_on_pinned_lower_and_symmetry":True,"structure":shape,"algorithm":"flint_rational_pairs_binary_sum","flint_version":a.version,"migrated_prefix":copied,"migrated_prefix_sha256":prefix_sha,"checkpoint":str(ck),"delta_payload_sha256":delta_sha,"input_report_sha256":REPORT_SHA,"witness_sha256":WITNESS_SHA,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"elapsed_s":time.monotonic()-st}
            tmp=out.with_suffix(".tmp")
            tmp.write_text(json.dumps(data,indent=2),encoding="utf-8");os.replace(tmp,out)
            emit("VP05_INDEPENDENT_AUDIT_REPORT",path=str(out),**data)
        if ndone==copied:
            # Recheck known benchmark and a second previously expensive row
            # with actual production decoding and canonical serialization.
            for number in (3059,3323):
                k=keys[number-1];t=time.monotonic()
                checked=native_pivot(a,k,a.decode(list(piv[k].items())),normal)
                encoded=canonical_row(a,checked)
                require(decode(encoded)==decode(ledger.get("normal",k)),"FLINT production exact reference mismatch")
                emit("VP05_FLINT_REFERENCE",done=number,terms=len(checked),elapsed_s=time.monotonic()-t,exact_match=True)
        for i in range(ndone,N):
            if time.monotonic()>=deadline:
                finish("VP05_INDEPENDENT_AUDIT_CHECKPOINT_NOT_PROOF");return
            k=keys[i]
            started=time.monotonic()
            r=native_pivot(a,k,a.decode(list(piv[k].items())),normal)
            require(not set(r)&piv.keys(),"Nonfree quotient coordinate")
            ledger.put("normal",i,k,canonical_row(a,r));ndone=i+1
            if ndone%25==0 or ndone in (copied+1,N) or time.monotonic()-started>60:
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
            require(not a.project({k:a.native(v) for k,v in exact.items()},normal),"Original source quotient nonzero at index "+str(i))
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

