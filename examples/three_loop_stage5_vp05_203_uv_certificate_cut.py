"""Find reusable, already independently certified exact pivots in the UV DAG.
No production mutation. A cut is accepted only when the old/new source
ancestry agrees and the old exact row specializes to the audited modular row.
The resulting cut is a plan for new exact replay, not proof of U,V.
"""
import ast,hashlib,json,sqlite3,time,sys
from functools import lru_cache
from pathlib import Path
from examples.three_loop_stage5_vp05_203_independent_audit import (
    BASE_SHA,BASE_FP,DELTA_FP,REPORT_SHA,WITNESS_SHA,N,require,digest,file_hash,load,table)
from examples.three_loop_stage5_vp05_203_independent_audit_source_corrected import EXPECTED_DELTA
UV_SHA="4e4e23bd9fb8558eed158438be370ff635f7c1596e08873a30f91702582f19ee"
PASS_SHA="77be13447ef0d9e103cfda6265f2298682739d79346b0e195c08c4e1e524a8e8"
PASS="VP05_INDEPENDENT_EIGHT_RULES_CONDITIONAL_EXACT_AUDIT_PASS"

@lru_cache(maxsize=32768)
def mod_expr(s,prime,z,d):
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) is int:return n.value%prime
        if isinstance(n,ast.Name) and n.id in ("z","d"):return z if n.id=="z" else d
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):
            v=visit(n.operand);return (-v if isinstance(n.op,ast.USub) else v)%prime
        if isinstance(n,ast.BinOp):
            u=visit(n.left)
            if isinstance(n.op,ast.Pow):
                exp=n.right
                neg=isinstance(exp,ast.UnaryOp) and isinstance(exp.op,ast.USub)
                if neg:exp=exp.operand
                require(isinstance(exp,ast.Constant) and type(exp.value) is int and exp.value>=0,"Exponent syntax")
                return pow(u,-exp.value if neg else exp.value,prime)
            v=visit(n.right)
            if isinstance(n.op,ast.Add):return (u+v)%prime
            if isinstance(n.op,ast.Sub):return (u-v)%prime
            if isinstance(n.op,ast.Mult):return u*v%prime
            if isinstance(n.op,ast.Div):return u*pow(v,-1,prime)%prime
        raise RuntimeError("Unsupported modular coefficient syntax")
    return visit(ast.parse(s.replace("^","**").strip(),mode="eval").body)

def index(w):
    nodes={tuple(n["key"]):n for n in w["nodes"]}
    sources={s["id"]:s for s in w["sources"]}
    require(len(nodes)==len(w["nodes"])==len(sources)==len(w["sources"])==w["source_count"]==w["pivot_count"] and {n["source"] for n in nodes.values()}==set(sources),"Witness inventory")
    seen=set()
    for k,n in nodes.items():
        require(all(tuple(h) in seen for h,c in n["deps"]),"Witness chronology")
        seen.add(k)
    return nodes,sources

def common_ancestry(old,osrc,new,nsrc):
    same=set()
    for k,n in new.items():
        if old.get(k)==n and osrc[n["source"]]==nsrc[n["source"]] and all(tuple(h) in same for h,c in n["deps"]):
            same.add(k)
    return same

def cut_graph(nodes,can_reuse):
    referenced={tuple(h) for n in nodes.values() for h,c in n["deps"]}
    roots=set(nodes)-referenced
    todo=list(sorted(roots));raw=set();reuse=set()
    while todo:
        k=todo.pop()
        if k in raw or k in reuse:continue
        if can_reuse(k):reuse.add(k);continue
        raw.add(k);todo.extend(tuple(h) for h,c in nodes[k]["deps"])
    kept=raw|reuse
    require(all(tuple(h) in kept for k in raw for h,c in nodes[k]["deps"]),"Cut missing dependency")
    return roots,raw,reuse

def run():
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    sys.setrecursionlimit(20000)
    st=time.monotonic();deadline=st+7140
    root=Path("output")
    uvpath=root/"vp05_stage5_203_uv_witness"/"report_1797659582865180900.json"
    oldpath=root/"vp05_stage5_203_coupled_witness"/"report_1797119066104011500.json"
    receipt=root/"vp05_stage5_203_independent_audit_source_corrected"/"report_1797639645554614300.json"
    hybrid=root/"vp05_stage5_203_hybrid"/"report_1797465071764375600.json"
    for p,h in ((uvpath,UV_SHA),(oldpath,WITNESS_SHA),(receipt,PASS_SHA),(hybrid,REPORT_SHA)):
        require(file_hash(p)==h,"Input pin "+str(p))
    uv=load(uvpath);oldw=load(oldpath);proof=load(receipt)
    require(uv["status"]=="VP05_UV_WITNESS_NOT_PROOF" and uv["source_count"]==30230 and uv["replayed_rank"]==76095 and uv["all_replayed_pivots_match"] and uv["audit_normals_match"],"UV witness scope")
    require(proof["status"]==PASS and all(proof[k]==N for k in ("normal_done","source_done","total","rank_lower_bound")) and proof["exact_quotient_source_membership"] and proof["conditional_on_pinned_lower_and_symmetry"] and proof["input_report_sha256"]==REPORT_SHA and proof["witness_sha256"]==WITNESS_SHA and proof["delta_payload_sha256"]==EXPECTED_DELTA,"Prior exact proof")
    point=tuple(uv["point"]);prime,z,d=point
    require(point==(1000003,17,7) and list(point)==oldw["point"]==proof["point"] and uv["masters"]==oldw["masters"],"Proof scope")
    pins=dict(uv["evidence"]);require(all(pins.get(k)==v for k,v in oldw["evidence"].items()),"Prior source evidence mismatch");pins.update({str(uvpath):UV_SHA,str(oldpath):WITNESS_SHA,str(receipt):PASS_SHA,str(hybrid):REPORT_SHA});w.b.r.check_pins(pins)
    new,nsrc=index(uv);old,osrc=index(oldw)
    same=common_ancestry(old,osrc,new,nsrc)
    print("VP05_UV_CUT_OVERLAP",json.dumps({"new_nodes":len(new),"old_nodes":len(old),"same_ancestry":len(same),"elapsed_s":time.monotonic()-st}),flush=True)
    base=root/"vp05_stage5_203_coupled_exact"/("checkpoint_"+BASE_FP+".json")
    delta=root/"vp05_stage5_203_hybrid"/("checkpoint_"+DELTA_FP+".json")
    env=load(base);s=env["payload"]
    require(digest(s)==env["sha256"]==BASE_SHA and s["fingerprint"]==BASE_FP and s["done"]==7209,"Base exact pin")
    exact=table(s["pivots"]);del env,s
    env=load(delta);s=env["payload"]
    require(digest(s)==env["sha256"]==EXPECTED_DELTA and s["fingerprint"]==DELTA_FP and s["base_digest"]==BASE_SHA and s["done"]==N and s["active"] is None,"Delta exact pin")
    added=table(s["added"]);require(len(exact)==7209 and len(added)==608 and not exact.keys()&added.keys(),"Prior exact inventory")
    exact.update(added);del env,s,added
    possible=same&exact.keys()
    ledger=Path(proof["checkpoint"])
    fp=ledger.stem.removeprefix("checkpoint_")
    db=sqlite3.connect(ledger.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        require(db.execute("SELECT fp FROM meta").fetchall()==[(fp,)] and db.execute("SELECT phase,count(*) FROM rows GROUP BY phase").fetchall()==[("source",N)],"Corrected audit ledger scope")
        keys=list(old)
        for i,k,payload,sha in db.execute("SELECT idx,key,payload,sha FROM rows WHERE phase='source' ORDER BY idx"):
            require(0<=i<N and k==json.dumps(keys[i]) and hashlib.sha256(payload.encode()).hexdigest()==sha,"Corrected audit row checksum")
        dest=root/"vp05_stage5_203_uv_certificate_cut";dest.mkdir(exist_ok=True)
        cutfp=digest({"uv":UV_SHA,"proof":PASS_SHA,"base":BASE_SHA,"delta":EXPECTED_DELTA,"code":file_hash(__file__)})
        ck=dest/f"checkpoint_{cutfp}.json"
        checked={}
        if ck.exists():
            obj=load(ck);require(digest(obj["payload"])==obj["sha256"] and obj["payload"]["fingerprint"]==cutfp,"Cut checkpoint")
            checked={tuple(k):v for k,v in obj["payload"]["checked"]}
            require(set(checked)<=possible and all(type(v) is bool for v in checked.values()),"Cut checkpoint scope")
        def save():
            p={"fingerprint":cutfp,"checked":[[list(k),v] for k,v in sorted(checked.items())]}
            tmp=ck.with_suffix(".tmp");tmp.write_text(json.dumps({"payload":p,"sha256":digest(p)}),encoding="utf-8");tmp.replace(ck)
        def reuse(k):
            if k not in possible:return False
            if k in checked:return checked[k]
            if time.monotonic()>=deadline:
                save();raise TimeoutError("Cut time budget; resume same launcher")
            rec=db.execute("SELECT payload,sha FROM rows WHERE phase='source' AND key=?",(json.dumps(k),)).fetchone()
            require(rec is not None and hashlib.sha256(rec[0].encode()).hexdigest()==rec[1],"Prior modular pivot")
            row={tuple(h):v for h,v in json.loads(rec[0])}
            try:
                ev={h:mod_expr(s,prime,z,d) for h,s in exact[k].items()}
                ok={h:v for h,v in ev.items() if v}==row
            except ValueError:ok=False # singular specialization: cannot reuse by this schedule
            checked[k]=ok
            if len(checked)%50==0:
                save();print("VP05_UV_CUT_PROGRESS",json.dumps({"checked":len(checked),"matched":sum(checked.values()),"elapsed_s":time.monotonic()-st}),flush=True)
            return ok
        roots,raw,reused=cut_graph(new,reuse);save()
        result=dest/f"report_{time.time_ns()}.json"
        kept=raw|reused
        out={"status":"VP05_UV_CERTIFICATE_CUT_NOT_PROOF","point":list(point),"full_nodes":len(new),"same_ancestry":len(same),"possible_exact":len(possible),"checked":len(checked),"matched":sum(checked.values()),"reused_pivots":len(reused),"new_source_rows":len(raw),"omitted_nodes":len(new)-len(kept),"roots":[list(k) for k in sorted(roots)],"reused_keys":[list(k) for k in sorted(reused)],"raw_keys":[list(k) for k in new if k in raw],"source_witness_sha256":UV_SHA,"prior_proof_sha256":PASS_SHA,"prior_exact_base_sha256":BASE_SHA,"prior_exact_delta_sha256":EXPECTED_DELTA,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
        w.b.r.check_pins(pins);w.j.cov.save_report(result,out)
        print("VP05_UV_CUT_REPORT",result,flush=True)
        print("VP05_UV_CUT_SUMMARY",json.dumps({k:out[k] for k in ("full_nodes","same_ancestry","possible_exact","checked","matched","reused_pivots","new_source_rows","omitted_nodes")}),flush=True)
    finally:db.close()
if __name__=="__main__":run()
