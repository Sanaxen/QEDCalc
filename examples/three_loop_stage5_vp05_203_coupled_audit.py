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
    # Bind to the unchanged producer, not the audit module's own source.
    fingerprint=hashlib.sha256(json.dumps({"pins":pins,"code":hashlib.sha256(Path(original.__file__).read_bytes()).hexdigest(),"targets":sorted(targets),"points":points},sort_keys=True).encode()).hexdigest()
    path=ROOT/("checkpoint_"+fingerprint+".json")
    b.v.require(path.is_file(),"Retry1 checkpoint missing")
    def digest(payload):
        h=hashlib.sha256()
        for chunk in json.JSONEncoder(sort_keys=True,separators=(",",":")).iterencode(payload):
            h.update(chunk.encode())
        return h.hexdigest()
    print("VP05_COUPLED_AUDIT_LOAD",str(path),flush=True)
    envelope=b.v.load(path);saved=envelope["payload"]
    b.v.require(envelope["sha256"]==digest(saved) and saved["fingerprint"]==fingerprint,"Checkpoint integrity")
    checkpoint_sha=envelope["sha256"]
    allrefs=[(tuple(k),tuple(ij)) for k,ij in saved["refs"]]
    done=saved["done"]
    b.v.require(77500<=done<=len(allrefs)==437483 and saved["round"]==3 and allrefs[:len(refs)]==refs and len(set(allrefs))==len(allrefs),"Checkpoint scope")
    b.v.require(all(len(k)==12 and ij in kernel and f.cov.sector(k)&203==f.cov.sector(k) for k,ij in allrefs),"Reference scope")
    b.v.require(len(saved["pivots"])==len(saved["relations"])==len(points)==2,"Lane count")
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    def normal(target,lane,prime):
        # Exact modular back substitution, including cancellations among paths.
        row={target:1};free={};used=set()
        while row:
            k=max(row,key=order);c=row.pop(k)
            if k not in lane:free[k]=c;continue
            used.add(k)
            for h,v in lane[k].items():
                if h==k:continue
                z=(row.get(h,0)-c*v)%prime
                if z:row[h]=z
                else:row.pop(h,None)
        return free,used
    lanes=[];free_union=set()
    for i,pt in enumerate(points):
        raw=saved["pivots"][i];lane={tuple(k):{tuple(h):v for h,v in r} for k,r in raw}
        b.v.require(len(lane)==len(raw)>=67408 and len(set(lane)&targets)>=8,"Rank scope")
        b.v.require(all(k not in masters and r.get(k)==1 and all(isinstance(v,int) and 0<v<pt[0] and (h==k or order(h)<order(k)) for h,v in r.items()) for k,r in lane.items()),"Triangular invariant")
        b.v.require(not any(x["candidate_only"] for x in saved["relations"][i]),"Protected-only relation")
        records=[]
        for k in sorted(targets):
            row,used=normal(k,lane,pt[0]);free=set(row)-masters;free_union.update(free)
            records.append({"target":list(k),"pivot":k in lane,"candidate_only":not free,"normal":[[list(h),v] for h,v in sorted(row.items())],"free_unknowns":[list(h) for h in sorted(free)],"used_pivots":[list(h) for h in sorted(used)]})
        lanes.append({"point":pt,"rank":len(lane),"records":records})
        print("VP05_COUPLED_AUDIT_LANE",json.dumps({"lane":i,"rank":len(lane),"resolved":[x["target"] for x in records if x["candidate_only"]],"free_counts":[len(x["free_unknowns"]) for x in records]}),flush=True)
        del lane,raw
    both=[x["target"] for x,y in zip(lanes[0]["records"],lanes[1]["records"]) if x["candidate_only"] and y["candidate_only"]]
    # Prioritize remaining coordinates, not the old broad queue.
    counts=collections.Counter(tuple(k) for lane in lanes for rec in lane["records"] for k in rec["free_unknowns"])
    seen=set(allrefs[:done]);proposals=collections.Counter()
    for k,n in sorted(counts.items()):
        if time.monotonic()>=deadline:raise TimeoutError("Audit time budget")
        for seed,ijs in f.inverse.inverse_seeds(k,kernel).items():
            if f.cov.sector(seed)&203!=f.cov.sector(seed):continue
            for ij in ijs:
                if (seed,ij) not in seen:proposals[(seed,ij)]+=n
    ranked=sorted(proposals,key=lambda x:(-proposals[x],sum(abs(v) for v in x[0]),x))
    b.r.check_pins(pins)
    dest=ROOT.parent/"vp05_stage5_203_coupled_audit";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_STAGE5_203_COUPLED_CHECKPOINT_AUDIT_NOT_PROOF","checkpoint":str(path),"checkpoint_payload_sha256":checkpoint_sha,"completed":done,"queued":len(allrefs),"lanes":lanes,"resolved_both":both,"free_union":[[list(k),n] for k,n in sorted(counts.items())],"inverse_proposals":[[list(k),list(ij),proposals[(k,ij)]] for k,ij in ranked],"s6_rd_proposals":sum(f.p.q.scope(k,9,6,5) for k,ij in ranked),"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_COUPLED_AUDIT_REPORT",str(result),flush=True)
    print("VP05_COUPLED_AUDIT_SUMMARY",json.dumps({"done":done,"resolved_both":both,"free_union":len(free_union),"proposals":len(ranked),"elapsed_s":time.monotonic()-st}),flush=True)
if __name__=="__main__":run()
