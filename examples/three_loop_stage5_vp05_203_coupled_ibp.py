"""Coupled sector203 IBP screen, exact source generation and modular selection.
Checkpoint after each batch; no fixed matrix/operation cap. Sampled results
are diagnostics only. Exact proof is a separate downstream operation.
"""
import json,time,hashlib,os,collections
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
    legacy=ROOT/"checkpoint_e59d4d0ef258a3177ecd33400bc08c779962eb8a03802cfb32b7a7dab91820b8.json"
    if path.exists() or legacy.exists():
        migrating=not path.exists()
        envelope=b.v.load(legacy if migrating else path);saved=envelope["payload"]
        expected=legacy.stem.removeprefix("checkpoint_") if migrating else fingerprint
        b.v.require(envelope["sha256"]==digest(saved) and saved["fingerprint"]==expected,"Checkpoint integrity")
        if migrating:
            b.v.require(saved["done"]==len(saved["refs"])==6912 and saved["round"]==2 and [len(x) for x in saved["pivots"]]==[6614,6614] and saved["relations"]==[[],[]],"Legacy checkpoint scope")
            print("VP05_COUPLED_IBP_MIGRATION",json.dumps({"done":6912,"round":2}),flush=True)
        refs=[(tuple(k),tuple(ij)) for k,ij in saved["refs"]]
        done=saved["done"];round_no=saved["round"]
        b.v.require(0<=done<=len(refs) and len(set(refs))==len(refs) and refs[:len(initial_refs)]==initial_refs and all(ij in kernel and f.cov.sector(k)&203==f.cov.sector(k) for k,ij in refs),"Checkpoint prefix")
        piv=[{tuple(k):{tuple(h):v for h,v in r} for k,r in lane} for lane in saved["pivots"]]
        relations=saved["relations"]
    seen=set(refs)
    # Verify normalized triangular pivots before reuse (including migration).
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    for lane,pt in zip(piv,points):
        b.v.require(all(k not in masters and r.get(k)==1 and all(0<v<pt[0] and (h==k or order(h)<order(k)) for h,v in r.items()) for k,r in lane.items()),"Checkpoint triangular invariant")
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
        # Include reverse dependencies: a target can be free while already
        # occurring in hundreds of nuisance pivot equations.
        frontier=set().union(*(unresolved(lane,k) for lane in piv for k in targets))
        linked=collections.Counter()
        for lane in piv:
            for lead,row in lane.items():
                if set(row)&frontier:
                    linked.update(set(row)-masters)
        frontier.update(linked)
        frontier={k for k in frontier if f.cov.sector(k)&203==f.cov.sector(k)}
        if not frontier:break
        round_no+=1
        # Fair shell growth in every direction, including empty shells.
        bounds=(8+round_no//3,6+round_no//3,2+round_no)
        proposals=collections.Counter()
        outside=0
        for k in sorted(frontier):
            if time.monotonic()>=deadline:break
            for seed,ijs in f.inverse.inverse_seeds(k,kernel).items():
                if f.cov.sector(seed)&203!=f.cov.sector(seed):continue
                for ij in ijs:
                    ref=(seed,ij)
                    if ref in seen:continue
                    if f.p.q.scope(seed,*bounds):
                        proposals[ref]+=1+linked[k]+(10 if k in targets else 0)
                    else:outside+=1
        if time.monotonic()>=deadline:
            round_no-=1;save();break
        print("VP05_COUPLED_IBP_FRONTIER",json.dumps({"round":round_no,"bounds":bounds,"frontier":len(frontier),"linked":len(linked),"new":len(proposals),"outside_occurrences":outside}),flush=True)
        if not proposals:
            save()
            if outside:continue
            break
        refs.extend(sorted(proposals,key=lambda x:(-proposals[x],sum(abs(v) for v in x[0]),x)));seen.update(proposals);save()
    b.r.check_pins(pins)
    result=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_STAGE5_203_COUPLED_IBP_MODULAR_NOT_PROOF","checkpoint":str(path),"completed":done,"queued":len(refs),"round":round_no,"target_pivots":[[list(k) for k in sorted(set(x)&targets)] for x in piv],"resolved_support":[[list(k) for k in sorted(x)] for x in resolved()],"relations":relations,"points":points,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_COUPLED_IBP_REPORT",result,flush=True)
if __name__=="__main__":run()
