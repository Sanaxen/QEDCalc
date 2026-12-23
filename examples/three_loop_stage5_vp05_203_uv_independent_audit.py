"""Read-only independent exact chronological certificate replay.
For each new original source R_i, verify R_i reduces under the already
certified 7817 rows and previously verified new rows to c_i P_i, c_i != 0.
By induction the exact spans coincide and all 30230 distinct triangular
pivots are independent. No sampled coefficients or construction active state
are used. Separate audit ledger; no production writes.
"""
import hashlib,json,sqlite3,sys,time
from pathlib import Path
from functools import lru_cache
from contextlib import closing
from examples import three_loop_stage5_vp05_203_uv_exact_unit as production
from examples import three_loop_stage5_vp05_203_uv_exact_flint as original
from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as unit
from examples import three_loop_stage5_vp05_203_uv_unit_migration as migration
from examples import three_loop_stage5_vp05_203_uv_audit_core as core
from examples.three_loop_stage5_vp05_203_uv_certificate_cut import (
    UV_SHA,PASS_SHA,PASS,BASE_SHA,BASE_FP,DELTA_FP,WITNESS_SHA,REPORT_SHA,EXPECTED_DELTA,
    N,require,digest,file_hash,load,table,index,common_ancestry)
from examples.three_loop_stage5_vp05_203_independent_audit import F,emit,decode
from examples.three_loop_stage5_vp05_203_independent_audit_flint import native_preflight
CUT_SHA=production.CUT_SHA
FOCUS_SHA=production.FOCUS_SHA
FREE=production.FREE
UV_REPORT_SHA="b3dd8cb6e741b1814ab5058d62402153a61659c037412ad342fb23113ba29bdc"
UV_FP="2d0274046e5fbf1083a764f8af132cd1f37b8f2746b05007d86ac3a1b9e01e66"
PREFIX="1dd94b388bd141eb88e14c0ffa8f575e4be439e0808fe9afc891aa8e39bac206"
TOTAL=22413

def remaining_sources(old,new,osrc,nsrc,raw,reused):
    # Independently inventory old source identity, not only pivot-key overlap.
    same=common_ancestry(old,osrc,new,nsrc)
    require(same==set(old) and reused<=same and not raw&reused and set(new)-(raw|reused)<=same,"Old source/cut scope")
    require(len({n["source"] for n in new.values()})==len(new),"Duplicate sources")
    return [nsrc[n["source"]] for k,n in new.items() if k not in same]

def run():
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    g,f,o,ea,b,j,p,sp=w.g,w.f,w.o,w.a,w.b,w.j,w.p,w.sp
    sys.setrecursionlimit(20000)
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    start=time.monotonic();deadline=start+43000
    a=native_preflight()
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
            raw=f.p.q.exact_row(k,kernel[ij],*ij)
        result={}
        for k,v in o.reduce_row(raw,lower).items():
            c=F.from_sympy(sp.sympify(v))
            if c:result[k]=unit.canonical(a,a.native(c))
        return result
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native_module
    from examples import three_loop_stage5_vp05_203_audit_flint_benchmark as arithmetic_module
    from examples import three_loop_stage5_vp05_203_uv_certificate_cut as cut_module
    helpers={m.__name__:file_hash(m.__file__) for m in (native_module,arithmetic_module,cut_module,w)}
    oldfp=digest({"helpers":helpers,"cut":CUT_SHA,"proof":PASS_SHA,"witness":UV_SHA,"focus":FOCUS_SHA,"prior_base":BASE_SHA,"prior_delta":EXPECTED_DELTA,"sources":sources,"code":file_hash(original.__file__),"flint":a.version,"sympy":sp.__version__})
    require(oldfp==migration.OLD_FP,"Frozen checkpoint fingerprint")
    require(sources[migration.OLD_DONE]["id"]==1839,"Profile source mismatch")
    fp=digest({"oldfp":oldfp,"code":file_hash(production.__file__),"unit":file_hash(unit.__file__),"migration":file_hash(migration.__file__)})

    require(fp==UV_FP,"Production fingerprint mismatch")
    path=root/"vp05_stage5_203_uv_exact_unit"/("checkpoint_"+UV_FP+".sqlite3")
    frozen=root/"vp05_stage5_203_uv_exact_flint"/("checkpoint_"+oldfp+".sqlite3")
    reportpath=path.parent/"report_1798037986743727600.json"
    require(file_hash(reportpath)==UV_REPORT_SHA,"UV result pin")
    report=load(reportpath)
    require(report["status"]=="VP05_UV_EXACT_CONSTRUCTED_PENDING_INDEPENDENT_AUDIT" and report["done"]==report["total"]==report["added_pivots"]==TOTAL and report["prior_certified_pivots"]==N and report["evidence"]==pins and report["migration_prefix_sha256"]==PREFIX and report["conditional_on_pinned_lower_and_symmetry"] and all(report[k] is False for k in ("production_inserted","full_closure_proven","promotion_ready")),"Result scope")
    require(Path(report["checkpoint"]).resolve()==path.resolve() and Path(report["original_checkpoint"]).resolve()==frozen.resolve(),"Result paths")
    rules={tuple(x["target"]):{k:unit.canonical(a,a.native(v)) for k,v in decode(x["row"]).items()} for x in report["rules"]}
    require(len(report["rules"])==len(rules)==2 and set(rules)==FREE and all(set(r)<=masters and len(r)==9 for r in rules.values()),"Rule scope")
    with closing(migration.readonly(frozen)) as olddb:
        olddb.execute("PRAGMA query_only=ON")
        require(olddb.execute("SELECT id,fp,done FROM meta").fetchall()==[(1,oldfp,155)] and not olddb.execute("SELECT 1 FROM active").fetchone() and migration.prefix_digest(olddb,155)==PREFIX,"Frozen prefix")
    with closing(migration.readonly(path)) as db:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        require(db.execute("SELECT id,fp,done FROM meta").fetchall()==[(1,UV_FP,TOTAL)] and not db.execute("SELECT 1 FROM active").fetchone(),"Completed production state")
        require(db.execute("SELECT old_fp,new_fp,count,prefix_sha FROM unit_migration").fetchall()==[(oldfp,UV_FP,155,PREFIX)] and migration.prefix_digest(db,155)==PREFIX,"Production migration")
        # Scan and checksum every saved payload, bind complete ordered inventory.
        full= migration.prefix_digest(db,TOTAL)
        require(db.execute("SELECT count(*) FROM finished").fetchone()[0]==TOTAL and db.execute("SELECT count(*) FROM pivots").fetchone()[0]==TOTAL,"Final ledger inventory")
        entries=db.execute("SELECT idx,key,sha FROM pivots ORDER BY idx").fetchall()
        keytexts=[x[1] for x in entries];shas=[x[2] for x in entries]
        keys=[tuple(json.loads(k)) for k in keytexts]
        require(all(i==x[0] for i,x in enumerate(entries)) and len(set(keys))==TOTAL and not set(keys)&(set(exact)|masters) and FREE<=set(keys),"Pivot inventory")
        locations={k:i for i,k in enumerate(keys)}
        @lru_cache(maxsize=256)
        def pivot(k):
            if k in exact:
                row={h:unit.canonical(a,v) for h,v in a.decode(list(exact[k].items())).items()}
            elif k in locations:
                blob,sha=db.execute("SELECT payload,sha FROM pivots WHERE idx=?",(locations[k],)).fetchone()
                require(sha==shas[locations[k]],"Saved pivot changed")
                row={h:unit.canonical(a,v) for h,v in production.unpack(a,blob,sha).items()}
            else:return None
            require(k in row and row[k][0]==row[k][1] and all(h==k or order(h)<order(k) for h in row),"Saved triangularity")
            return row
        for k,r in rules.items():core.reduce_rule(a,k,r,pivot,masters,order,unit.canonical)
        emit("VP05_UV_AUDIT_RULES_PRECHECK",matched=2,proof=False)
        modules={name:file_hash(mod.__file__) for name,mod in sorted(sys.modules.items()) if name.startswith(("examples.","qedcalc.")) and getattr(mod,"__file__",None) and str(mod.__file__).endswith(".py")}
        afp=digest({"production":UV_FP,"inventory":full,"receipt":UV_REPORT_SHA,"code":file_hash(__file__),"modules":modules,"flint":a.version,"sympy":sp.__version__})
        dest=root/"vp05_stage5_203_uv_independent_audit";dest.mkdir(exist_ok=True)
        ck=dest/("checkpoint_"+afp+".sqlite3")
        require(not any(x!=ck for x in dest.glob("checkpoint_*.sqlite3")),"Different audit checkpoint exists")
        with closing(sqlite3.connect(ck)) as aud:
            aud.execute("PRAGMA synchronous=FULL")
            aud.execute("CREATE TABLE IF NOT EXISTS meta(fp TEXT PRIMARY KEY)")
            aud.execute("CREATE TABLE IF NOT EXISTS verified(idx INTEGER PRIMARY KEY,key TEXT,sha TEXT,chain TEXT)")
            aud.execute("CREATE TABLE IF NOT EXISTS active(id INTEGER PRIMARY KEY CHECK(id=1),idx INTEGER,steps INTEGER,payload BLOB,sha TEXT,chain TEXT)")
            meta=aud.execute("SELECT fp FROM meta").fetchall()
            if not meta:
                require(not aud.execute("SELECT 1 FROM verified").fetchone() and not aud.execute("SELECT 1 FROM active").fetchone(),"Orphan audit state")
                with aud:aud.execute("INSERT INTO meta VALUES(?)",(afp,))
            else:require(meta==[(afp,)],"Audit fingerprint")
            done,chain=core.verify_prefix(aud.execute("SELECT idx,key,sha,chain FROM verified ORDER BY idx"),keytexts,shas,afp)
            active=aud.execute("SELECT idx,steps,payload,sha,chain FROM active WHERE id=1").fetchone()
            require(active is None or (active[0]==done and done<TOTAL and active[4]==chain and active[1]>=0),"Active audit prefix")
            emit("VP05_UV_AUDIT_START",done=done,total=TOTAL,active=active is not None,prior_certified=N,checkpoint=str(ck),production_inventory_sha256=full,elapsed_s=time.monotonic()-start)
            while done<TOTAL:
                if time.monotonic()>=deadline:break
                ts=time.monotonic();last=ts
                if active:
                    row=production.unpack(a,active[2],active[3]);steps=active[1];active=None
                else:row=source_row(sources[done]);steps=0
                target=keys[done]
                def save():
                    blob,sha=production.pack(row)
                    with aud:aud.execute("INSERT OR REPLACE INTO active VALUES(1,?,?,?,?,?)",(done,steps,blob,sha,chain))
                    emit("VP05_UV_AUDIT_ACTIVE",done=done,total=TOTAL,steps=steps,terms=len(row),elapsed_s=time.monotonic()-start)
                while row:
                    k=max(row,key=order)
                    if k==target:break
                    require(k in exact or (k in locations and locations[k]<done),"Source cannot be reduced by verified prefix at "+str(done))
                    core.subtract_pivot(a,row,k,pivot(k),order,unit.canonical)
                    steps+=1;now=time.monotonic()
                    if now-last>=60 or now>=deadline:save();last=now
                    if now>=deadline:break
                if time.monotonic()>=deadline:
                    save();break
                core.verify_relation(row,pivot(target),target,order)
                newchain=core.chain(chain,done,keytexts[done],shas[done])
                with aud:
                    aud.execute("INSERT INTO verified VALUES(?,?,?,?)",(done,keytexts[done],shas[done],newchain))
                    aud.execute("DELETE FROM active")
                chain=newchain;done+=1
                if done%25==0 or done in (1,TOTAL) or time.monotonic()-ts>=60:
                    emit("VP05_UV_AUDIT_PROGRESS",done=done,total=TOTAL,rank_lower_bound=N+done,steps=steps,row_s=time.monotonic()-ts,elapsed_s=time.monotonic()-start)
            if done<TOTAL:
                emit("VP05_UV_AUDIT_CHECKPOINT_NOT_PROOF",done=done,total=TOTAL);return
            for k,r in rules.items():core.reduce_rule(a,k,r,pivot,masters,order,unit.canonical)
            b.r.check_pins(pins)
            require(file_hash(reportpath)==UV_REPORT_SHA and migration.prefix_digest(db,TOTAL)==full,"Final immutable inputs")
            status="VP05_UV_INDEPENDENT_CONDITIONAL_EXACT_AUDIT_PASS"
            result=dest/f"report_{time.time_ns()}.json"
            j.cov.save_report(result,{"status":status,"done":done,"total":TOTAL,"prior_certified":N,"rank_lower_bound":N+done,"exact_source_span_equality":True,"rules_checked":2,"conditional_on_pinned_lower_and_symmetry":True,"input_report_sha256":UV_REPORT_SHA,"production_inventory_sha256":full,"audit_chain_sha256":chain,"checkpoint":str(ck),"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
            emit("VP05_UV_AUDIT_REPORT",status=status,path=str(result),done=done,rules_checked=2,rank_lower_bound=N+done,elapsed_s=time.monotonic()-start)
if __name__=="__main__":run()
