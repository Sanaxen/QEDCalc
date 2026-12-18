"""Read-only diagnostic for the first failing modular witness row after FLINT completion."""
import hashlib,json,sqlite3,sys,time
from contextlib import closing
from pathlib import Path
import sympy
from examples import three_loop_stage5_vp05_203_independent_audit as old_engine
from examples import three_loop_stage5_vp05_203_independent_audit_fast as fast_engine
from examples import three_loop_stage5_vp05_203_audit_flint_benchmark as pilot
from examples.three_loop_stage5_vp05_203_independent_audit import (
    F,REPORT_SHA,BASE_SHA,BASE_FP,DELTA_FP,WITNESS_SHA,N,
    require,digest,file_hash,load,decode,mod_value,modular_rank_step,structural,table,emit)
EXPECTED_DELTA=pilot.DELTA_SHA
RETRY_FP="30c74cf7901af8f5a974fb141ccb6ebea744488dd941a7183ed03880c4b6c126"
PREFIX="c7c5608246da121e0a139f6377142ce5c7281570442c76c3c7efbfff883d4a7e"

def trace_rank(raw,node,previous,order,prime):
    row=dict(raw);k=tuple(node["key"]);scale=node["scale"]
    for i,(dep,c) in enumerate(node["deps"]):
        h=tuple(dep);lead=max(row,key=order) if row else None
        if not (0<c<prime and row.get(h)==c and lead==h):
            return {"ok":False,"stage":"dependency","dependency_index":i,"expected_key":h,"actual_lead":lead,"expected_coefficient":c,"actual_coefficient":row.get(h),"remaining_terms":len(row)}
        pivot=previous(h)
        require(pivot.get(h)==1,"Saved modular pivot unit")
        for q,v in pivot.items():
            u=(row.get(q,0)-c*v)%prime
            if u:row[q]=u
            else:row.pop(q,None)
    lead=max(row,key=order) if row else None
    coefficient=row.get(k)
    return {"ok":bool(row and lead==k and 0<scale<prime and coefficient*scale%prime==1),
            "stage":"pivot_scale","expected_key":k,"actual_lead":lead,
            "expected_scale":scale,"expected_coefficient":pow(scale,-1,prime) if 0<scale<prime else None,
            "actual_coefficient":coefficient,"actual_scale":pow(coefficient,-1,prime) if coefficient else None,
            "remaining_terms":len(row),"residual_sample":[[h,row[h]] for h in sorted(row,key=order,reverse=True)[:8]]}

def field_difference(a,b):
    diff=[(k,a.get(k,0),b.get(k,0)) for k in sorted(a.keys()|b.keys()) if a.get(k,0)!=b.get(k,0)]
    return {"equal":not diff,"exact_terms":len(a),"historical_terms":len(b),"different_terms":len(diff),"sample":diff[:16]}

def read_prefix(db,phase,keys):
    n=0
    for i,k,payload,sha in db.execute("SELECT idx,key,payload,sha FROM rows WHERE phase=? ORDER BY idx",(phase,)):
        require(i==n and i<len(keys) and json.loads(k)==list(keys[i]) and hashlib.sha256(payload.encode()).hexdigest()==sha,"Ledger prefix checksum/key")
        n+=1
    return n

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
    # Reconstruct the existing fingerprint using the original production code
    # (the diagnostic is __main__, so it does not enter the module inventory).
    modules={name:file_hash(mod.__file__) for name,mod in sorted(sys.modules.items()) if name.startswith(("examples.","qedcalc.")) and getattr(mod,"__file__",None) and str(mod.__file__).endswith(".py")}
    fp=digest({"base":BASE_SHA,"delta":delta_sha,"report":REPORT_SHA,"witness":WITNESS_SHA,"code":file_hash(Path(__file__).with_name("three_loop_stage5_vp05_203_independent_audit_flint.py")),"modules":modules,"sympy":sympy.__version__,"flint":"0.8.0","ground":"python","fast_fp":pilot.FP})
    require(fp==RETRY_FP,"Retry1 code/input fingerprint mismatch")
    path=root/"vp05_stage5_203_independent_audit_flint_retry1"/("checkpoint_"+RETRY_FP+".sqlite3")
    keys=sorted(piv,key=order)
    with closing(fast_engine.readonly(path)) as db:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        require(db.execute("SELECT fp FROM meta").fetchall()==[(RETRY_FP,)],"Ledger fingerprint")
        require(db.execute("SELECT old_fp,new_fp,count,prefix_sha FROM flint_migration").fetchall()==[(pilot.FP,RETRY_FP,3340,PREFIX)],"Ledger migration receipt")
        require(fast_engine.prefix_digest(db,keys,3340)==PREFIX,"Migrated prefix")
        ndone=read_prefix(db,"normal",keys);sdone=read_prefix(db,"source",mkeys)
        require(ndone==N and 50<=sdone<75,"Unexpected stopped progress")
        require(db.execute("SELECT DISTINCT phase FROM rows ORDER BY phase").fetchall()==[("normal",),("source",)],"Phase inventory")
        def saved(phase,k):
            rec=db.execute("SELECT payload,sha FROM rows WHERE phase=? AND key=?",(phase,json.dumps(k))).fetchone()
            require(rec is not None and hashlib.sha256(rec[0].encode()).hexdigest()==rec[1],"Saved row checksum")
            return json.loads(rec[0])
        for k,row in rules.items():require(decode(saved("normal",k))==row,"Rule mismatch")
        emit("VP05_RANK_DIAG_CHECKPOINT",normal_done=ndone,source_done=sdone,rules_matched=8,read_only=True,checkpoint=str(path))
        prior={}
        # Replay only the short source prefix and first failed row.
        for i in range(sdone+1):
            node=nodes[i];record=sources[node["source"]]
            if record["id"]<0:
                require(record["symmetry_index"]==-record["id"]-1 and 0<=record["symmetry_index"]<len(sym),"Symmetry reference")
                raw=e.p.decode(sym[record["symmetry_index"]])
            else:
                k=tuple(record["seed"]);ij=tuple(record["derivative"])
                require(ij in kernel and e.f.cov.sector(k)&203==e.f.cov.sector(k),"IBP reference")
                raw=e.f.p.q.exact_row(k,kernel[ij],*ij)
            reduced=e.o.reduce_row(raw,lower)
            exact={k:F.from_sympy(sympy.sympify(v)) for k,v in reduced.items()}
            field={k:mod_value(v,point) for k,v in exact.items() if v};field={k:v for k,v in field.items() if v}
            historical=e.f.p.field_row(reduced,point)
            historical={k:int(v)%prime for k,v in historical.items() if int(v)%prime}
            difference=field_difference(field,historical)
            if i<sdone:
                result=modular_rank_step(field,node,prior.__getitem__,order,prime)
                require(result=={tuple(k):v for k,v in saved("source",mkeys[i])},"Source prefix replay differs")
                prior[mkeys[i]]=result
                if not difference["equal"]:emit("VP05_RANK_DIAG_PREFIX_DIFFERENCE",index=i,source=record,**difference)
                continue
            emit("VP05_RANK_DIAG_FAILURE",index=i,row_number=i+1,source=record,point=point,expected_node=node,field_difference=difference,exact_trace=trace_rank(field,node,prior.__getitem__,order,prime),historical_trace=trace_rank(historical,node,prior.__getitem__,order,prime),read_only=True)
        e.b.r.check_pins(pins)
        db.rollback()
    emit("VP05_RANK_DIAG_DONE",status="DIAGNOSTIC_NOT_PROOF",normal_done=ndone,source_done=sdone,elapsed_s=time.monotonic()-st)

if __name__=="__main__":run()
