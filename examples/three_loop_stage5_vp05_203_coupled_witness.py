"""Coupled sector203 IBP screen, exact source generation and modular selection.
Checkpoint after each batch; no fixed matrix/operation cap. Sampled results
are diagnostics only. Exact proof is a separate downstream operation.
"""
import json,time,hashlib,os,collections
from pathlib import Path
from examples import three_loop_stage5_vp05_203_coupled_ibp as original
from examples import three_loop_stage5_vp05_203_conditional_angular as g
from examples import three_loop_stage5_vp05_202203_dot_focus as f
o=g.o;a=g.a;b=g.b;j=g.j;p=g.p;sp=g.sp
ROOT=g.ROOT.parent/"vp05_stage5_203_coupled_ibp"
AUDIT=ROOT.parent/"vp05_stage5_203_coupled_audit"/"report_1797117962969959100.json"
AUDIT_SHA="dc64ebe70b96a9a27d0fd120f846d83f73a18acb05a4dcc5dbeeb258a917e9e2"
def insert(row,piv,graph,source,masters,targets,prime):
    row=dict(row);deps=[]
    while row:
        nuisance=set(row)-targets-masters
        hit=set(row)&targets
        if not nuisance and not hit:
            raise ValueError("Protected-only relation during replay")
        k=max(nuisance or hit)
        if k not in piv:
            scale=pow(row[k],-1,prime)
            row={h:v*scale%prime for h,v in row.items()}
            piv[k]=row
            graph[k]=(source,tuple(deps),scale)
            return k
        c=row[k];deps.append((k,c))
        for h,v in piv[k].items():
            q=(row.get(h,0)-c*v)%prime
            if q:row[h]=q
            else:row.pop(h,None)
    return None

def witness_keys(graph,roots):
    visited=set();pending=list(roots)
    while pending:
        k=pending.pop()
        if k in visited:continue
        visited.add(k)
        pending.extend(h for h,c in graph[k][1])
    return visited

def run():
    st=time.monotonic();deadline=st+43000
    b.r.check_pins({str(g.SOURCE):g.SHA,str(g.RECEIPT):g.RECEIPT_SHA})
    src=b.v.load(g.SOURCE);pins=dict(src["evidence"]);pins[str(g.SOURCE)]=g.SHA;b.r.check_pins(pins)
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==10 and not masters&residuals[0],"Scope")
    targets=residuals[0]
    b.v.require(pins.get(str(g.RECEIPT))==g.RECEIPT_SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Required pins")
    lower={}
    def add(k,r):
        b.v.require(set(r)<=masters,"Support")
        if k in masters:
            delta={k:sp.S.One};a.add(delta,r,-1);b.v.require(not delta,"Protected identity");return
        if k in lower:o.s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    for x in src["exact_rules"]:add(tuple(x["target"]),p.decode(x["row"]))
    for k,v in src["auxiliary_exact_rules"]:add(tuple(k),p.decode(v))
    oldpath=o.e.joint.pa.ROOT/"report_1796816194363796400.json"
    b.v.require(str(oldpath) in pins,"Parent pin")
    for k,v in b.v.load(oldpath)["integrated_rules"]:add(tuple(k),o.e.joint.pa.s.lower.decode(v))
    kernel=a.old.build_kernel(a.old.build_family_spec("VP05_full").propagators)
    b.v.require(a.old.digest(kernel)==a.f.e.b.c.PIN,"Kernel")
    # Reuse original source references, not sampled coefficients.
    checkpoint=f.joint.ROOT/"round03.json"
    b.v.require(str(checkpoint) in pins,"Source checkpoint pin")
    base=f.validate_sources(b.v.load(checkpoint)["sources"],kernel)
    prior=f.PREVIOUS_REPORT
    b.v.require(str(prior) in pins and pins[str(prior)]==f.PREVIOUS_SHA,"Additional source pin")
    extra=[(tuple(k),tuple(ij)) for k,ij in b.v.load(prior)["extra_sources"]]
    refs=list(dict.fromkeys(base+extra))
    b.v.require(all(ij in kernel and f.cov.sector(k)&203==f.cov.sector(k) for k,ij in refs),"Source reference scope")
    points=f.p.old.POINTS
    b.r.check_pins({str(AUDIT):AUDIT_SHA})
    audit=b.v.load(AUDIT)
    pins[str(AUDIT)]=AUDIT_SHA
    b.v.require(audit["completed"]==77500 and audit["queued"]==437483 and audit["status"]=="VP05_STAGE5_203_COUPLED_CHECKPOINT_AUDIT_NOT_PROOF","Audit scope")
    free={tuple(k) for k,n in audit["free_union"]}
    wanted=targets-free
    b.v.require(len(free)==2 and len(wanted)==8 and free<=targets,"Target scope")
    # Original fingerprint excludes the new audit receipt.
    source_pins={k:v for k,v in pins.items() if k!=str(AUDIT)}
    fp=hashlib.sha256(json.dumps({"pins":source_pins,"code":hashlib.sha256(Path(original.__file__).read_bytes()).hexdigest(),"targets":sorted(targets),"points":points},sort_keys=True).encode()).hexdigest()
    path=ROOT/("checkpoint_"+fp+".json")
    b.v.require(str(path)==audit["checkpoint"],"Checkpoint path")
    print("VP05_WITNESS_LOAD",str(path),flush=True)
    env=b.v.load(path);saved=env["payload"]
    h=hashlib.sha256()
    for chunk in json.JSONEncoder(sort_keys=True,separators=(",",":")).iterencode(saved):h.update(chunk.encode())
    b.v.require(h.hexdigest()==env["sha256"]==audit["checkpoint_payload_sha256"] and saved["fingerprint"]==fp,"Checkpoint digest")
    b.v.require(saved["done"]==77500 and saved["round"]==3 and len(saved["refs"])==437483,"Saved scope")
    allrefs=[(tuple(k),tuple(ij)) for k,ij in saved["refs"][:77500]]
    b.v.require(allrefs[:len(refs)]==refs and len(set(allrefs))==len(allrefs),"Reference prefix")
    expected={tuple(k):{tuple(h):v for h,v in row} for k,row in saved["pivots"][0]}
    b.v.require(len(expected)==67408 and set(expected)&targets==wanted,"Saved target pivots")
    checkpoint_digest=env["sha256"]
    del env,saved
    pt=points[0];prime=pt[0]
    b.v.require(list(pt)==audit["lanes"][0]["point"],"Replay point")
    piv={};graph={};sym=b.v.load(g.RECEIPT)["equations"]
    def consume(row,source):
        key=insert(f.p.field_row(o.reduce_row(row,lower),pt),piv,graph,source,masters,targets,prime)
        if key is not None:b.v.require(key in expected and piv[key]==expected[key],"Saved pivot mismatch")
    for i,row in enumerate(sym):consume(p.decode(row),-i-1)
    done=0
    for i,(k,ij) in enumerate(allrefs):
        if wanted<=piv.keys():break
        if time.monotonic()>=deadline:raise TimeoutError("Witness replay time budget")
        b.v.require(ij in kernel and f.cov.sector(k)&203==f.cov.sector(k),"IBP source scope")
        consume(f.p.q.exact_row(k,kernel[ij],*ij),i)
        done=i+1
        if done%1000==0:print("VP05_WITNESS_PROGRESS",json.dumps({"done":done,"rank":len(piv),"target_pivots":len(wanted&piv.keys()),"elapsed_s":time.monotonic()-st}),flush=True)
    b.v.require(wanted<=piv.keys(),"Missing target pivot")
    # Verify the normal rows independently from the replayed triangular pivots.
    def normal(k):
        row={k:1};out={}
        def order(h):return (2 if h not in targets and h not in masters else 1 if h in targets else 0,h)
        while row:
            h=max(row,key=order);c=row.pop(h)
            if h not in piv:out[h]=c;continue
            for q,v in piv[h].items():
                if q==h:continue
                z=(row.get(q,0)-c*v)%prime
                if z:row[q]=z
                else:row.pop(q,None)
        return out
    records=[]
    allkeys=set()
    for rec in audit["lanes"][0]["records"]:
        k=tuple(rec["target"])
        if k not in wanted:continue
        b.v.require(normal(k)=={tuple(h):v for h,v in rec["normal"]},"Audit normal mismatch")
        roots={tuple(h) for h in rec["used_pivots"]}
        keys=witness_keys(graph,roots);allkeys.update(keys)
        ids=sorted({graph[h][0] for h in keys})
        records.append({"target":list(k),"pivot_count":len(keys),"source_ids":ids})
        print("VP05_WITNESS_TARGET",json.dumps({"target":k,"pivots":len(keys),"sources":len(ids)}),flush=True)
    ids=sorted({graph[k][0] for k in allkeys})
    sources=[{"id":i,"symmetry_index":-i-1} if i<0 else {"id":i,"seed":list(allrefs[i][0]),"derivative":list(allrefs[i][1])} for i in ids]
    # Preserve chronological insertion order: each dependency precedes its child.
    nodes=[{"key":list(k),"source":graph[k][0],"deps":[[list(h),c] for h,c in graph[k][1]],"scale":graph[k][2]} for k in graph if k in allkeys]
    b.r.check_pins(pins)
    dest=ROOT.parent/"vp05_stage5_203_coupled_witness";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_STAGE5_203_COUPLED_WITNESS_NOT_PROOF","checkpoint_payload_sha256":checkpoint_digest,"point":pt,"replayed_ibp":done,"replayed_rank":len(piv),"masters":[list(k) for k in sorted(masters)],"free_targets":[list(k) for k in sorted(free)],"targets":records,"sources":sources,"nodes":nodes,"source_count":len(sources),"pivot_count":len(nodes),"all_replayed_pivots_match":True,"audit_normals_match":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_WITNESS_REPORT",str(result),flush=True)
    print("VP05_WITNESS_SUMMARY",json.dumps({"replayed":done,"rank":len(piv),"sources":len(sources),"pivots":len(nodes),"elapsed_s":time.monotonic()-st}),flush=True)
if __name__=="__main__":run()
