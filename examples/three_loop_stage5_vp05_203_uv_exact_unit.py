"""Unit-normalized exact UV continuation using the certified row space.
All arithmetic over QQ(d,z); modular evidence is only a scope/result check.
Old exact span replaces its complete 7817-source subset, even when its
generic pivot schedule differs from the historical finite-field schedule.
New source rows are never truncated according to sampled dependencies.
"""
import hashlib,json,sqlite3,sys,time,zlib
from examples import three_loop_stage5_vp05_203_uv_exact_flint as original
from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as unit
from examples import three_loop_stage5_vp05_203_uv_unit_migration as migration
from pathlib import Path
from functools import lru_cache
from examples.three_loop_stage5_vp05_203_uv_certificate_cut import (
    UV_SHA,PASS_SHA,PASS,BASE_SHA,BASE_FP,DELTA_FP,WITNESS_SHA,REPORT_SHA,EXPECTED_DELTA,
    N,require,digest,file_hash,load,table,index,common_ancestry)
from examples.three_loop_stage5_vp05_203_independent_audit import F,emit
from examples.three_loop_stage5_vp05_203_independent_audit_flint import native_preflight,canonical_row,exact_exponents
CUT_SHA="98f4aaf78190c5192f1392d16e53e1da4eb4d3a6a91df11fbb1e08259c7717da"
FOCUS_SHA="685b1b0dc4da8c575f63312402ddce80266e201392b6aafe3b414ed7f816b242"
FREE={(1,1,-1,1,0,-1,1,1,0,0,0,0),(1,1,-1,1,0,0,1,2,0,0,0,0)}

def remaining_sources(old,new,osrc,nsrc,raw,reused):
    same=common_ancestry(old,osrc,new,nsrc)
    require(same==set(old),"Old witness not a common complete source subset")
    require(len(raw|reused)==len(raw)+len(reused) and reused<=same and set(new)-(raw|reused)<=same,"Cut coverage")
    # Every old source is in the independently certified exact span.  Replace
    # the whole subset, not only the individual modular-pivot matches.
    return [nsrc[n["source"]] for k,n in new.items() if k not in same]

def eliminate_step(a,row,k,pivot):
    require(k in row and pivot[k][0]==pivot[k][1],"Pivot unit")
    c=row.pop(k);minus=(-c[0],c[1])
    for h,v in pivot.items():
        if h==k:continue
        delta=a.multiply(minus,v)
        q=a.add(row[h],delta) if h in row else delta
        if q[0]==0:row.pop(h,None)
        else:row[h]=q

def normalize(a,row,k):
    n,d=row[k];scale=(d,n)
    return {h:(a.one,a.one) if h==k else a.multiply(c,scale) for h,c in row.items()}

def poly_data(p):
    return [[list(exact_exponents(k)),str(v.numerator),str(v.denominator)] for k,v in sorted(p.to_dict().items())]

def pack(row):
    data=[[list(k),poly_data(v[0]),poly_data(v[1])] for k,v in sorted(row.items())]
    blob=zlib.compress(json.dumps(data,separators=(",",":")).encode(),1)
    return blob,hashlib.sha256(blob).hexdigest()

def unpack(a,blob,sha):
    require(hashlib.sha256(blob).hexdigest()==sha,"Native row checksum")
    def poly(data):
        return a.ctx.from_dict({tuple(k):a.fmpq(int(n),int(d)) for k,n,d in data})
    data=json.loads(zlib.decompress(blob));row={tuple(k):(poly(n),poly(d)) for k,n,d in data}
    require(len(row)==len(data) and all(n!=0 and d!=0 for n,d in row.values()),"Native row format")
    return row

def field_value(v,pt):
    # Native polynomial context is (d,z); historical point is (p,z,d).
    p,z,d=pt
    def ev(poly):
        return sum(int(c.numerator)*pow(int(c.denominator)%p,-1,p)*pow(d,int(i),p)*pow(z,int(j),p) for (i,j),c in poly.to_dict().items())%p
    return ev(v[0])*pow(ev(v[1]),-1,p)%p

def run():
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    g,f,o,ea,b,j,p,sp=w.g,w.f,w.o,w.a,w.b,w.j,w.p,w.sp
    sys.setrecursionlimit(20000)
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    start=time.monotonic();deadline=start+43000
    a=unit.install(native_preflight())
    from examples.three_loop_stage5_vp05_203_audit_flint_benchmark import test_arithmetic
    test_arithmetic(a,a.native,a.sympy)
    emit("VP05_UV_UNIT_ARITHMETIC",status="PASS")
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
            if c:result[k]=a.native(c)
        return result
    dest=root/"vp05_stage5_203_uv_exact_unit";dest.mkdir(exist_ok=True)
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native_module
    from examples import three_loop_stage5_vp05_203_audit_flint_benchmark as arithmetic_module
    from examples import three_loop_stage5_vp05_203_uv_certificate_cut as cut_module
    helpers={m.__name__:file_hash(m.__file__) for m in (native_module,arithmetic_module,cut_module,w)}
    oldfp=digest({"helpers":helpers,"cut":CUT_SHA,"proof":PASS_SHA,"witness":UV_SHA,"focus":FOCUS_SHA,"prior_base":BASE_SHA,"prior_delta":EXPECTED_DELTA,"sources":sources,"code":file_hash(original.__file__),"flint":a.version,"sympy":sp.__version__})
    require(oldfp==migration.OLD_FP,"Frozen checkpoint fingerprint")
    require(sources[migration.OLD_DONE]["id"]==1839,"Profile source mismatch")
    fp=digest({"oldfp":oldfp,"code":file_hash(__file__),"unit":file_hash(unit.__file__),"migration":file_hash(migration.__file__)})
    path=dest/("checkpoint_"+fp+".sqlite3")
    require(not any(x!=path for x in dest.glob("checkpoint_*.sqlite3")),"Existing different UV exact checkpoint")
    frozen=root/"vp05_stage5_203_uv_exact_flint"/("checkpoint_"+oldfp+".sqlite3")
    migration_sha=migration.migrate(frozen,path,fp)
    db=sqlite3.connect(path)
    try:
        db.execute("PRAGMA synchronous=FULL");db.execute("PRAGMA journal_mode=DELETE")
        db.execute("CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), fp TEXT, done INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS pivots (idx INTEGER PRIMARY KEY, key TEXT UNIQUE, payload BLOB, sha TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS active (id INTEGER PRIMARY KEY CHECK(id=1), idx INTEGER, steps INTEGER, payload BLOB, sha TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS finished (idx INTEGER PRIMARY KEY, key TEXT)")
        m=db.execute("SELECT fp,done FROM meta WHERE id=1").fetchone()
        if m is None:
            require(all(db.execute("SELECT count(*) FROM "+t).fetchone()[0]==0 for t in ("pivots","active","finished")),"Orphan exact state")
            db.execute("INSERT INTO meta VALUES (1,?,0)",(fp,));db.commit();done=0
        else:
            require(m[0]==fp and 0<=m[1]<=len(sources),"Exact ledger fingerprint");done=m[1]
        finished=db.execute("SELECT idx,key FROM finished ORDER BY idx").fetchall()
        require(len(finished)==done and all(i==idx for i,(idx,k) in enumerate(finished)),"Exact source prefix")
        keys={}
        for idx,k,blob,sha in db.execute("SELECT idx,key,payload,sha FROM pivots ORDER BY idx"):
            require(0<=idx<done and finished[idx][1]==k and hashlib.sha256(blob).hexdigest()==sha,"Exact pivot checksum/index")
            key=tuple(json.loads(k));require(key not in exact and key not in masters and key not in keys,"Pivot key scope")
            keys[key]=idx
        require(len(keys)==sum(k is not None for _,k in finished),"Pivot prefix inventory")
        @lru_cache(maxsize=32)
        def pivot(k):
            if k in exact:r=a.decode(list(exact[k].items()))
            else:
                blob,sha=db.execute("SELECT payload,sha FROM pivots WHERE idx=?",(keys[k],)).fetchone()
                r={h:unit.canonical(a,c) for h,c in unpack(a,blob,sha).items()}
            require(k in r and r[k][0]==r[k][1] and all(h==k or order(h)<order(k) for h in r),"Decoded pivot structure")
            return r
        active=db.execute("SELECT idx,steps,payload,sha FROM active WHERE id=1").fetchone()
        require(active is None or (active[0]==done and done<len(sources)),"Active row index")
        emit("VP05_UV_EXACT_START",done=done,total=len(sources),prior_certified=N,added=len(keys),active=active is not None,checkpoint=str(path),elapsed_s=time.monotonic()-start)
        def save_active(row,steps):
            blob,sha=pack(row)
            with db:db.execute("INSERT OR REPLACE INTO active VALUES (1,?,?,?,?)",(done,steps,blob,sha))
        def finish_source(row,k):
            ks=json.dumps(k) if k is not None else None
            with db:
                if k is not None:
                    blob,sha=pack(row);db.execute("INSERT INTO pivots VALUES (?,?,?,?)",(done,ks,blob,sha))
                db.execute("INSERT INTO finished VALUES (?,?)",(done,ks))
                db.execute("DELETE FROM active")
                db.execute("UPDATE meta SET done=? WHERE id=1",(done+1,))
            if k is not None:keys[k]=done
        while done<len(sources) and time.monotonic()<deadline:
            ts=time.monotonic();lastsave=ts
            if active:
                row={h:unit.canonical(a,c) for h,c in unpack(a,active[2],active[3]).items()};steps=active[1];active=None
            else:row=source_row(sources[done]);steps=0
            while row:
                k=max(row,key=order)
                if k in masters:
                    save_active(row,steps)
                    emit("VP05_UV_EXACT_PROTECTED_RELATION",done=done,terms=len(row),source=sources[done]["id"])
                    return
                if k not in exact and k not in keys:break
                eliminate_step(a,row,k,pivot(k));steps+=1
                now=time.monotonic()
                if now-lastsave>=60 or now>=deadline:
                    save_active(row,steps);lastsave=now
                    emit("VP05_UV_EXACT_ACTIVE",done=done,total=len(sources),steps=steps,terms=len(row),elapsed_s=now-start)
                if now>=deadline:
                    emit("VP05_UV_EXACT_CHECKPOINT_NOT_PROOF",done=done,total=len(sources));return
            lead=max(row,key=order) if row else None
            if lead is not None:row=normalize(a,row,lead)
            if done==migration.OLD_DONE:
                require(lead==(0,1,-2,2,0,0,2,0,0,0,0,0) and len(row)==193 and steps==120,"Profile row shape mismatch")
                emit("VP05_UV_UNIT_PROFILE_REPLAY",source=1839,terms=len(row),steps=steps,row_s=time.monotonic()-ts)
            finish_source(row,lead);done+=1
            if done==migration.OLD_DONE+1 or done%25==0 or time.monotonic()-ts>=60 or lead in FREE:
                emit("VP05_UV_EXACT_PROGRESS",done=done,total=len(sources),added=len(keys),uv_pivots=len(FREE&keys.keys()),terms=len(row),steps=steps,row_s=time.monotonic()-ts,elapsed_s=time.monotonic()-start)
        if done<len(sources):
            emit("VP05_UV_EXACT_CHECKPOINT_NOT_PROOF",done=done,total=len(sources));return
        rules=[]
        for target in sorted(FREE):
            row={target:(a.one,a.one)}
            while row:
                k=max(row,key=order)
                if k in masters:break
                if k not in exact and k not in keys:break
                eliminate_step(a,row,k,pivot(k))
            if not set(row)<=masters:
                emit("VP05_UV_EXACT_UNRESOLVED",target=target,remaining=[list(k) for k in sorted(set(row)-masters)])
                return
            for lane in focus["lanes"]:
                want=next(x for x in lane["targets"] if tuple(x["target"])==target)
                got={k:field_value(v,lane["point"]) for k,v in row.items()}
                require({k:v for k,v in got.items() if v}=={tuple(k):v for k,v in want["normal"]},"Final UV field mismatch")
            rules.append({"target":list(target),"row":canonical_row(a,row)})
        b.r.check_pins(pins)
        result=dest/f"report_{time.time_ns()}.json"
        j.cov.save_report(result,{"status":"VP05_UV_EXACT_CONSTRUCTED_PENDING_INDEPENDENT_AUDIT","rules":rules,"done":done,"total":len(sources),"prior_certified_pivots":N,"added_pivots":len(keys),"checkpoint":str(path),"migration_prefix_sha256":migration_sha,"original_checkpoint":str(frozen),"arithmetic":"unit_normalized","conditional_on_pinned_lower_and_symmetry":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
        emit("VP05_UV_EXACT_REPORT",path=str(result),status="VP05_UV_EXACT_CONSTRUCTED_PENDING_INDEPENDENT_AUDIT",rules=2,done=done,elapsed_s=time.monotonic()-start)
    finally:db.close()
if __name__=="__main__":run()
