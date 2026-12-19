"""Reconstruct a sampled source DAG for the two final UV reductions.
The 77500+9365 IBP source prefix and both pre-existing checkpoints stay
immutable. Replay only the first field point. Persist dependency records
transactionally; the output is input for exact replay, not a proof.
"""
import hashlib,json,sqlite3,time,zlib
from pathlib import Path
from examples.three_loop_stage5_vp05_203_uv_focus import FREE, digest, load_pin, require, normal, enc, RECEIPT_SHA
UV_SHA="685b1b0dc4da8c575f63312402ddce80266e201392b6aafe3b414ed7f816b242"
BATCH=250

def step(row,expected,active,masters,order,prime):
    row=dict(row);deps=[]
    while row:
        k=max(row,key=order);c=row[k]
        require(k not in masters,"Protected relation")
        if k not in active:
            scale=pow(c,-1,prime)
            require(expected.get(k)=={h:v*scale%prime for h,v in row.items()},"Saved pivot mismatch")
            return k,scale,deps
        deps.append((active[k],c))
        for h,v in expected[k].items():
            n=(row.get(h,0)-c*v)%prime
            if n:row[h]=n
            else:row.pop(h,None)
    return None,0,[]

def roots(k,piv,order,prime):
    row={k:1};out={};used=set()
    while row:
        h=max(row,key=order);c=row.pop(h)
        if h not in piv:out[h]=c;continue
        used.add(h)
        for q,v in piv[h].items():
            if q==h:continue
            n=(row.get(q,0)-c*v)%prime
            if n:row[q]=n
            else:row.pop(q,None)
    return out,used

def pack(seq,key,scale,deps):
    blob=zlib.compress(json.dumps([list(key),scale,deps],separators=(",",":")).encode(),1)
    return blob,hashlib.sha256(str(seq).encode()+b":"+blob).hexdigest()

def unpack(seq,blob,sha):
    require(hashlib.sha256(str(seq).encode()+b":"+blob).hexdigest()==sha,"DAG row checksum")
    k,s,d=json.loads(zlib.decompress(blob))
    return tuple(k),s,d

def run():
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    g,f,o,a,b,j,p,sp=w.g,w.f,w.o,w.a,w.b,w.j,w.p,w.sp
    start=time.monotonic();deadline=start+7140
    uvpath=w.ROOT.parent/"vp05_stage5_203_uv_focus"/"report_1797648057679603200.json"
    uv=load_pin(uvpath,UV_SHA)
    require(uv["status"]=="VP05_UV_FOCUSED_MODULAR_NOT_PROOF" and uv["completed"]==9365 and uv["queued"]==195126 and uv["bounds"]==[11,6,6] and uv["protected_relations"]==[[],[]],"UV report scope")
    require(len(uv["lanes"])==2 and all({tuple(t["target"]) for t in x["targets"]}==FREE and all(t["candidate_only"] for t in x["targets"]) for x in uv["lanes"]),"UV target scope")
    pins=dict(uv["evidence"]);pins[str(uvpath)]=UV_SHA;b.r.check_pins(pins)
    src=load_pin(g.SOURCE,g.SHA);boundary=load_pin(j.s.lower.SOURCE,j.s.lower.SHA)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    rs=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    require(len(masters)==63 and len(rs)==2 and rs[0]==rs[1] and len(rs[0])==10 and FREE<=rs[0] and not masters&rs[0],"Scope")
    targets=rs[0]
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    lower={}
    def add(k,r):
        require(set(r)<=masters,"Lower support")
        if k in masters:
            delta={k:sp.S.One};a.add(delta,r,-1);require(not delta,"Protected identity");return
        if k in lower:o.s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    for x in src["exact_rules"]:add(tuple(x["target"]),p.decode(x["row"]))
    for k,v in src["auxiliary_exact_rules"]:add(tuple(k),p.decode(v))
    oldpath=o.e.joint.pa.ROOT/"report_1796816194363796400.json"
    require(str(oldpath) in pins,"Parent pin")
    for k,v in b.v.load(oldpath)["integrated_rules"]:add(tuple(k),o.e.joint.pa.s.lower.decode(v))
    kernel=a.old.build_kernel(a.old.build_family_spec("VP05_full").propagators)
    require(a.old.digest(kernel)==a.f.e.b.c.PIN,"Kernel")
    audit=load_pin(w.AUDIT,w.AUDIT_SHA)
    pt=f.p.old.POINTS[0];prime=pt[0]
    require(list(pt)==uv["lanes"][0]["point"]==audit["lanes"][0]["point"],"Point")
    base=Path(audit["checkpoint"]);print("VP05_UV_WITNESS_LOAD",str(base),flush=True)
    env=b.v.load(base);saved=env["payload"];base_sha=digest(saved)
    require(base_sha==env["sha256"]==audit["checkpoint_payload_sha256"]==uv["base_payload_sha256"] and saved["done"]==77500 and saved["round"]==3 and len(saved["refs"])==437483,"Base scope")
    refs=[(tuple(k),tuple(ij)) for k,ij in saved["refs"][:77500]]
    raw=saved["pivots"][0]
    expected={tuple(k):{tuple(h):v for h,v in r} for k,r in raw}
    require(len(expected)==len(raw)==67408 and set(expected)&targets==targets-FREE,"Base rank")
    for x in audit["lanes"][0]["records"]:
        require(normal(tuple(x["target"]),expected,order,prime)=={tuple(k):v for k,v in x["normal"]},"Base normal")
    del env,saved,raw
    basekeys=set(expected)
    ck=Path(uv["checkpoint"]);env=b.v.load(ck);saved=env["payload"];delta_sha=digest(saved)
    require(delta_sha==env["sha256"] and ck.stem=="checkpoint_"+saved["fingerprint"] and saved["queue_sha256"]==uv["queue_sha256"] and saved["done"]==9365 and saved["relations"]==[[],[]],"Delta scope")
    raw=saved["pivots"][0];delta={tuple(k):{tuple(h):v for h,v in r} for k,r in raw}
    require(len(delta)==len(raw)==8687 and not set(delta)&basekeys,"Delta rank")
    expected.update(delta);del delta,env,saved,raw
    require(len(expected)==76095 and set(expected)&targets==targets and not set(expected)&masters and all(r.get(k)==1 and all(0<v<prime and (h==k or order(h)<order(k)) for h,v in r.items()) for k,r in expected.items()),"Final triangularity")
    for x in uv["lanes"][0]["targets"]:
        require(normal(tuple(x["target"]),expected,order,prime)=={tuple(k):v for k,v in x["normal"]} and set(tuple(k) for k,v in x["normal"])<=masters,"Final normal")
    refs.extend((tuple(k),tuple(ij)) for k,ij in uv["consumed_sources"])
    require(len(refs)==len(set(refs))==86865 and all(len(k)==12 and ij in kernel and f.cov.sector(k)&203==f.cov.sector(k) for k,ij in refs),"References")
    sym=b.v.load(g.RECEIPT)["equations"];ns=len(sym);total=ns+len(refs)
    dest=w.ROOT.parent/"vp05_stage5_203_uv_witness";dest.mkdir(exist_ok=True)
    fp=digest({"uv":UV_SHA,"base":base_sha,"delta":delta_sha,"point":list(pt),"symmetry_count":ns,"code":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    path=dest/f"checkpoint_{fp}.sqlite3"
    db=sqlite3.connect(path)
    try:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), fingerprint TEXT, done INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS dag (seq INTEGER PRIMARY KEY, payload BLOB, sha TEXT)")
        meta=db.execute("SELECT fingerprint,done FROM meta WHERE id=1").fetchone()
        if meta is None:
            require(db.execute("SELECT count(*) FROM dag").fetchone()[0]==0,"Orphan DAG")
            db.execute("INSERT INTO meta VALUES(1,?,0)",(fp,));db.commit();done=0
        else:
            require(meta[0]==fp and 0<=meta[1]<=total,"DAG fingerprint");done=meta[1]
        active={};byseq={}
        for seq,blob,sha in db.execute("SELECT seq,payload,sha FROM dag ORDER BY seq"):
            k,scale,deps=unpack(seq,blob,sha)
            require(0<=seq<done and k in expected and k not in active and 0<scale<prime and all(q in byseq and 0<c<prime for q,c in deps),"DAG prefix")
            require((k in basekeys)==(seq<ns+77500),"DAG stage")
            active[k]=seq;byseq[seq]=k
        if done>=ns+77500:require(basekeys<=active.keys(),"Base prefix incomplete")
        print("VP05_UV_WITNESS_START",json.dumps({"done":done,"total":total,"rank":len(active),"checkpoint":str(path),"elapsed_s":time.monotonic()-start}),flush=True)
        def save():
            db.execute("UPDATE meta SET done=? WHERE id=1",(done,));db.commit()
            print("VP05_UV_WITNESS_PROGRESS",json.dumps({"done":done,"total":total,"rank":len(active),"uv_pivots":len(FREE&active.keys()),"elapsed_s":time.monotonic()-start}),flush=True)
        while done<total and time.monotonic()<deadline:
            if done<ns:row=p.decode(sym[done])
            else:
                k,ij=refs[done-ns];row=f.p.q.exact_row(k,kernel[ij],*ij)
            row=f.p.field_row(o.reduce_row(row,lower),pt)
            k,scale,deps=step(row,expected,active,masters,order,prime)
            if k is not None:
                require((k in basekeys)==(done<ns+77500),"Replay stage")
                blob,sha=pack(done,k,scale,deps)
                db.execute("INSERT INTO dag VALUES(?,?,?)",(done,blob,sha))
                active[k]=done;byseq[done]=k
            done+=1
            if done==ns+77500:require(set(active)==basekeys,"Base replay mismatch")
            if done%BATCH==0:save()
        save()
        if done<total:
            print("VP05_UV_WITNESS_CHECKPOINT_NOT_PROOF",flush=True);return
        require(set(active)==set(expected),"Final replay mismatch")
        def get(seq):
            blob,sha=db.execute("SELECT payload,sha FROM dag WHERE seq=?",(seq,)).fetchone()
            return unpack(seq,blob,sha)
        def sourceid(seq):return -seq-1 if seq<ns else seq-ns
        records=[];needed=set()
        for target in sorted(FREE):
            row,used=roots(target,expected,order,prime)
            require(set(row)<=masters,"Target support")
            visited=set();todo=[active[k] for k in used]
            while todo:
                seq=todo.pop()
                if seq in visited:continue
                visited.add(seq);_,_,deps=get(seq)
                todo.extend(q for q,c in deps)
            needed.update(visited)
            records.append({"target":list(target),"pivot_count":len(visited),"source_ids":sorted(sourceid(seq) for seq in visited)})
        nodes=[];sources=[]
        for seq in sorted(needed):
            k,scale,deps=get(seq);sid=sourceid(seq)
            nodes.append({"key":list(k),"source":sid,"deps":[[list(byseq[q]),c] for q,c in deps],"scale":scale})
            if sid<0:sources.append({"id":sid,"symmetry_index":-sid-1})
            else:
                seed,ij=refs[sid];sources.append({"id":sid,"seed":list(seed),"derivative":list(ij)})
        b.r.check_pins(pins)
        result=dest/f"report_{time.time_ns()}.json"
        j.cov.save_report(result,{"status":"VP05_UV_WITNESS_NOT_PROOF","point":list(pt),"point_order":["prime","z","d"],"base_payload_sha256":base_sha,"delta_payload_sha256":delta_sha,"checkpoint":str(path),"replayed_ibp":len(refs),"replayed_rank":len(active),"masters":[list(k) for k in sorted(masters)],"free_targets":[],"targets":records,"sources":sources,"nodes":nodes,"source_count":len(sources),"pivot_count":len(nodes),"all_replayed_pivots_match":True,"audit_normals_match":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
        print("VP05_UV_WITNESS_REPORT",result,flush=True)
        print("VP05_UV_WITNESS_SUMMARY",json.dumps({"replayed":len(refs),"rank":len(active),"sources":len(sources),"pivots":len(nodes),"elapsed_s":time.monotonic()-start}),flush=True)
    finally:db.close()
if __name__=="__main__":run()
