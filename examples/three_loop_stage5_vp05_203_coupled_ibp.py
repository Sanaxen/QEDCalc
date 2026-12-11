"""Coupled sector203 IBP screen, exact source generation and modular selection.
Checkpoint after each batch; no fixed matrix/operation cap. Sampled results
are diagnostics only. Exact proof is a separate downstream operation.
"""
import json,time,hashlib,os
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
    # Nuisance first, then target, then protected columns. Sparse modular
    # triangular elimination avoids materializing a huge dense matrix.
    piv=[{} for _ in points]; relations=[[] for _ in points]
    def insert(row,lane):
        prime=points[lane][0];row=dict(row)
        while row:
            nuisance=set(row)-targets-masters
            hit=set(row)&targets
            if not nuisance and not hit:
                relations[lane].append({"candidate_only":True,"row":[[list(k),v] for k,v in sorted(row.items())]});return
            k=max(nuisance or hit)
            if k not in piv[lane]:
                c=pow(row[k],-1,prime);row={h:v*c%prime for h,v in row.items()}
                piv[lane][k]=row
                if not nuisance:relations[lane].append({"candidate_only":False,"row":[[list(h),v] for h,v in sorted(row.items())]})
                return
            c=row[k]
            for h,v in piv[lane][k].items():
                q=(row.get(h,0)-c*v)%prime
                if q:row[h]=q
                else:row.pop(h,None)
    def consume(k,ij):
        raw=f.p.q.exact_row(k,kernel[ij],*ij)
        row=o.reduce_row(raw,lower)
        for lane,pt in enumerate(points):insert(f.p.field_row(row,pt),lane)
    ROOT.mkdir(exist_ok=True)
    fingerprint=hashlib.sha256(json.dumps({"pins":pins,"code":hashlib.sha256(open(__file__,"rb").read()).hexdigest(),"targets":sorted(targets),"points":points},sort_keys=True).encode()).hexdigest()
    path=ROOT/("checkpoint_"+fingerprint+".json")
    done=0;round_no=0
    initial_refs=refs.copy()
    def digest(payload):
        return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    if path.exists():
        envelope=b.v.load(path);saved=envelope["payload"]
        b.v.require(envelope["sha256"]==digest(saved) and saved["fingerprint"]==fingerprint,"Checkpoint integrity")
        refs=[(tuple(k),tuple(ij)) for k,ij in saved["refs"]]
        done=saved["done"];round_no=saved["round"]
        b.v.require(0<=done<=len(refs) and len(set(refs))==len(refs) and refs[:len(initial_refs)]==initial_refs and all(ij in kernel and f.cov.sector(k)&203==f.cov.sector(k) for k,ij in refs),"Checkpoint prefix")
        piv=[{tuple(k):{tuple(h):v for h,v in r} for k,r in lane} for lane in saved["pivots"]]
        relations=saved["relations"]
    seen=set(refs)
    def unresolved(lane,target):
        pending=[target];visited=set();free=set()
        while pending:
            k=pending.pop()
            if k in visited or k in masters:continue
            visited.add(k)
            if k in lane:pending.extend(set(lane[k])-{k})
            else:free.add(k)
        return free
    def resolved():
        return [{k for k in targets if not unresolved(lane,k)} for lane in piv]
    def save():
        payload={"fingerprint":fingerprint,"refs":[[list(k),list(ij)] for k,ij in refs],"done":done,"round":round_no,"pivots":[[[list(k),[[list(h),v] for h,v in sorted(r.items())]] for k,r in sorted(lane.items())] for lane in piv],"relations":relations}
        tmp=path.with_suffix(".tmp")
        with tmp.open("w",encoding="utf-8") as out:json.dump({"payload":payload,"sha256":digest(payload)},out,separators=(",",":"));out.flush();os.fsync(out.fileno())
        os.replace(tmp,path)
        print("VP05_COUPLED_IBP_CHECKPOINT",json.dumps({"done":done,"queued":len(refs),"round":round_no,"ranks":[len(x) for x in piv],"target_pivots":[len(set(x)&targets) for x in piv],"resolved_support":[len(x) for x in resolved()],"candidate_relations":[sum(x["candidate_only"] for x in lane) for lane in relations],"elapsed_s":time.monotonic()-st}),flush=True)
    # Include exact symmetry equations in both lanes once.
    if done==0 and not any(piv):
        rec=b.v.load(g.RECEIPT)
        for r in rec["equations"]:
            row=o.reduce_row(p.decode(r),lower)
            for lane,pt in enumerate(points):insert(f.p.field_row(row,pt),lane)
        save()
    while time.monotonic()<deadline:
        while done<len(refs) and time.monotonic()<deadline:
            consume(*refs[done]);done+=1
            if done%250==0:save()
        save()
        if done<len(refs):break
        if any(any(x["candidate_only"] for x in lane) for lane in relations):break
        if all(x==targets for x in resolved()):break
        # Expand from unresolved coordinates in their triangular normal forms.
        frontier=set()
        for lane in piv:
            pending=list(targets);visited=set()
            while pending:
                k=pending.pop()
                if k in visited or k in masters:continue
                visited.add(k)
                if k in lane:pending.extend(set(lane[k])-{k})
                elif f.cov.sector(k)&203==f.cov.sector(k):frontier.add(k)
        round_no+=1
        bounds=(8+round_no//3,6+round_no//3,2+round_no)
        new=set()
        for k in sorted(frontier):
            for seed,ijs in f.inverse.inverse_seeds(k,kernel).items():
                if f.cov.sector(seed)&203!=f.cov.sector(seed) or not f.p.q.scope(seed,*bounds):continue
                new.update((seed,ij) for ij in ijs if (seed,ij) not in seen)
        if not new:
            # No accessible source at this shell. Record rather than spin.
            save();break
        refs.extend(sorted(new,key=lambda x:(sum(abs(v) for v in x[0]),x)));seen.update(new);save()
    b.r.check_pins(pins)
    result=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_STAGE5_203_COUPLED_IBP_MODULAR_NOT_PROOF","checkpoint":str(path),"completed":done,"queued":len(refs),"round":round_no,"target_pivots":[[list(k) for k in sorted(set(x)&targets)] for x in piv],"resolved_support":[[list(k) for k in sorted(x)] for x in resolved()],"relations":relations,"points":points,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_COUPLED_IBP_REPORT",result,flush=True)
if __name__=="__main__":run()
