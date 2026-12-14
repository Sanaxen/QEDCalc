"""Separate hybrid continuation; immutable original checkpoint, exact arithmetic.
All Fermat results verified by polynomial cross multiplication, not sampled equality.
"""
import json,time,hashlib,os,collections, sympy, sys
from examples import three_loop_stage5_vp05_203_fermat_row_benchmark as fb
from examples import three_loop_stage5_vp05_203_fermat_benchmark as prior
from sympy import QQ
from pathlib import Path
from examples import three_loop_stage5_vp05_203_coupled_ibp as original
from examples import three_loop_stage5_vp05_203_conditional_angular as g
from examples import three_loop_stage5_vp05_202203_dot_focus as f
o=g.o;a=g.a;b=g.b;j=g.j;p=g.p;sp=g.sp
ROOT=g.ROOT.parent/"vp05_stage5_203_coupled_ibp"
AUDIT=ROOT.parent/"vp05_stage5_203_coupled_audit"/"report_1797117962969959100.json"
AUDIT_SHA="dc64ebe70b96a9a27d0fd120f846d83f73a18acb05a4dcc5dbeeb258a917e9e2"
def dynamic_insert(row,piv,masters,order,F):
    row=dict(row)
    while row:
        k=max(row,key=order)
        if k in masters:return row,k
        if k not in piv:
            scale=row[k]
            return {h:v/scale for h,v in row.items()},k
        c=row[k]
        for h,v in piv[k].items():
            q=row.get(h,F.zero)-c*v
            if q:row[h]=q
            else:row.pop(h,None)
    return {},None

def verify_update(q,x,c,y):
    return q.numer*x.denom*c.denom*y.denom == (x.numer*c.denom*y.denom-c.numer*y.numer*x.denom)*q.denom

def run():
    sys.setrecursionlimit(20000)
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
    WITNESS=ROOT.parent/"vp05_stage5_203_coupled_witness"/"report_1797119066104011500.json"
    SHA="02dbe5603f20c80317b8e127ae532bc62a8d64d1b263bea938638f5fd5de8d6e"
    b.r.check_pins({str(WITNESS):SHA,str(AUDIT):AUDIT_SHA})
    w=b.v.load(WITNESS);audit=b.v.load(AUDIT)
    pins.update({str(WITNESS):SHA,str(AUDIT):AUDIT_SHA})
    b.r.check_pins(pins)
    free={tuple(k) for k in w["free_targets"]}
    wanted=targets-free
    b.v.require(len(free)==2 and len(wanted)==8 and free<=targets and masters=={tuple(k) for k in w["masters"]},"Witness scope")
    nodes=w["nodes"];sources={x["id"]:x for x in w["sources"]}
    b.v.require(len(nodes)==len(sources)==7817 and len({tuple(n["key"]) for n in nodes})==len(nodes) and {n["source"] for n in nodes}==set(sources),"Witness inventory")
    sym=b.v.load(g.RECEIPT)["equations"]
    F=fb.F
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    base=prior.ROOT/("checkpoint_"+prior.FP+".json")
    env=b.v.load(base);s=env["payload"]
    b.v.require(prior.digest(s)==env["sha256"]==fb.PIN and s["fingerprint"]==prior.FP and s["done"]==7209 and s["dynamic_order"],"Base checkpoint pin")
    stored={tuple(k):r for k,r in s["pivots"]}
    b.v.require(len(stored)==7209,"Base inventory")
    def structural(k,r):
        keys=[tuple(h) for h,v in r]
        return k not in masters and len(set(keys))==len(keys) and dict((tuple(h),v) for h,v in r).get(k)=="1" and all(h==k or order(h)<order(k) for h in keys)
    b.v.require(all(structural(k,r) for k,r in stored.items()),"Base triangular structure")
    dest=prior.ROOT.parent/"vp05_stage5_203_hybrid";dest.mkdir(exist_ok=True)
    # Bind both parser and continuation code, domain version and inherited evidence.
    fingerprint=prior.digest({"base":fb.PIN,"pins":pins,"code":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"parser":hashlib.sha256(Path(fb.__file__).read_bytes()).hexdigest(),"sympy":sympy.__version__})
    ck=dest/("checkpoint_"+fingerprint+".json")
    done=7209;added=[];active=None
    def encode(r):return [[list(k),str(F.to_sympy(v))] for k,v in sorted(r.items())]
    def decode(r):return {tuple(k):fb.parse(v) for k,v in r}
    def save():
        data={"fingerprint":fingerprint,"base_digest":fb.PIN,"done":done,"added":added,"active":active}
        tmp=ck.with_suffix(".tmp")
        with tmp.open("w",encoding="utf-8") as out:
            json.dump({"payload":data,"sha256":prior.digest(data)},out,separators=(",",":"));out.flush();os.fsync(out.fileno())
        os.replace(tmp,ck)
    if ck.exists():
        envelope=b.v.load(ck);data=envelope["payload"]
        b.v.require(envelope["sha256"]==prior.digest(data) and data["fingerprint"]==fingerprint and data["base_digest"]==fb.PIN,"Hybrid checkpoint integrity")
        done=data["done"];added=data["added"];active=data["active"]
        b.v.require(7209<=done<=7817 and len(added)==done-7209,"Hybrid checkpoint scope")
        for k,r in added:
            k=tuple(k);b.v.require(k not in stored and structural(k,r),"Added triangular structure");stored[k]=r
        if active is not None:b.v.require(active["index"]==done and done<7817,"Active row index")
    # Lazy row decode, bounded LRU; original text never rewritten.
    cache=collections.OrderedDict()
    def get(k):
        if k in cache:cache.move_to_end(k);return cache[k]
        t=time.monotonic();r=decode(stored[k])
        b.v.require(r.get(k)==F.one and all(r.values()),"Exact decoded pivot")
        cache[k]=r
        if len(cache)>128:cache.popitem(last=False)
        dt=time.monotonic()-t
        if dt>2:print("VP05_HYBRID_DECODE",json.dumps({"key":k,"elapsed_s":dt,"terms":len(r)}),flush=True)
        return r
    print("VP05_HYBRID_START",json.dumps({"done":done,"checkpoint":str(ck),"active":active is not None,"elapsed_s":time.monotonic()-st}),flush=True)
    stats={"native_coefficients":0,"fermat_coefficients":0,"native_s":0.0,"fermat_s":0.0,"verify_s":0.0}
    serial=0;last_save=time.monotonic()
    # Provisional threshold based on actual coefficient term counts, not matrix size.
    def size(v):return len(v.numer)+len(v.denom)
    def text(v):return str(v)
    def eliminate(row,k,pivot):
        nonlocal serial
        c=row[k];heavy=[];light=[]
        for h,v in pivot.items():
            x=row.get(h,F.zero)
            # Avoid external calls for zeros, units, or simple coefficients.
            if h!=k and c and v and c not in (F.one,-F.one) and v not in (F.one,-F.one) and size(c)*size(v)+size(x)>=12000:
                heavy.append(h)
            else:light.append(h)
        t=time.monotonic()
        updates={h:row.get(h,F.zero)-c*pivot[h] for h in light}
        stats["native_coefficients"]+=len(light);stats["native_s"]+=time.monotonic()-t
        if heavy:
            expressions=["("+text(row.get(h,F.zero))+")-("+text(c)+")*("+text(pivot[h])+")" for h in heavy]
            serial+=1
            t=time.monotonic()
            ans,wall,fmt=fb.fermat_batch(expressions,dest,time.time_ns())
            b.v.require(len(ans)==len(heavy),"Fermat output count")
            vals=[fb.parse(x) for x in ans]
            stats["fermat_s"]+=time.monotonic()-t
            t=time.monotonic()
            for h,q in zip(heavy,vals):
                b.v.require(verify_update(q,row.get(h,F.zero),c,pivot[h]),"Fermat polynomial identity mismatch")
                updates[h]=q
            stats["verify_s"]+=time.monotonic()-t;stats["fermat_coefficients"]+=len(heavy)
            print("VP05_HYBRID_FERMAT",json.dumps({"done":done,"batch":serial,"coefficients":len(heavy),"wall_s":wall,"format_s":fmt,"totals":stats}),flush=True)
        for h,q in updates.items():
            if q:row[h]=q
            else:row.pop(h,None)
        b.v.require(k not in row,"Pivot cancellation")
    def raw_row(i):
        s=sources[nodes[i]["source"]]
        if s["id"]<0:
            b.v.require(s["symmetry_index"]==-s["id"]-1,"Symmetry index")
            r=p.decode(sym[s["symmetry_index"]])
        else:
            k=tuple(s["seed"]);ij=tuple(s["derivative"])
            b.v.require(ij in kernel and f.cov.sector(k)&203==f.cov.sector(k),"Source reference")
            r=f.p.q.exact_row(k,kernel[ij],*ij)
        r={k:F.from_sympy(sp.sympify(v)) for k,v in o.reduce_row(r,lower).items()}
        return {k:v for k,v in r.items() if v}
    for i in range(done,len(nodes)):
        if time.monotonic()>=deadline:break
        t=time.monotonic()
        row=decode(active["row"]) if active is not None else raw_row(i)
        steps=active["steps"] if active is not None else 0
        while row:
            k=max(row,key=order)
            if k in masters:raise RuntimeError("Protected-only exact relation")
            if k not in stored:break
            # Persist completed elimination prefix before expensive external work.
            if time.monotonic()-last_save>=60:
                active={"index":i,"row":encode(row),"steps":steps};save();last_save=time.monotonic()
            if time.monotonic()>=deadline:
                active={"index":i,"row":encode(row),"steps":steps};save();return
            try:
                eliminate(row,k,get(k))
            except Exception:
                active={"index":i,"row":encode(row),"steps":steps};save();raise
            steps+=1
        if not row:raise RuntimeError("Unexpected dependent source")
        scale=row[k];row={h:v/scale for h,v in row.items()}
        r=encode(row);b.v.require(structural(k,r),"New pivot structure")
        stored[k]=r;added.append([list(k),r]);done=i+1;active=None
        cache[k]=row
        if len(cache)>128:cache.popitem(last=False)
        # Atomic checkpoint for every completed source.
        save();last_save=time.monotonic()
        print("VP05_HYBRID_PROGRESS",json.dumps({"done":done,"total":7817,"steps":steps,"terms":len(row),"row_s":time.monotonic()-t,"elapsed_s":time.monotonic()-st,"stats":stats}),flush=True)
    rules=[];unresolved=[]
    if done==len(nodes):
        for k in sorted(wanted):
            row={k:F.one};out={}
            while row:
                h=max(row,key=order)
                if h not in stored:out[h]=row.pop(h);continue
                eliminate(row,h,get(h))
            if not set(out)<=masters|free:
                unresolved.append({"target":list(k),"normal":encode(out),"extra":[list(h) for h in sorted(set(out)-masters-free)]});continue
            expr={h:F.to_sympy(v) for h,v in out.items()}
            checks=[]
            for lane in audit["lanes"]:
                rec=next(x for x in lane["records"] if tuple(x["target"])==k)
                try:checks.append(f.p.field_row(expr,tuple(lane["point"]))=={tuple(h):v for h,v in rec["normal"]})
                except (ZeroDivisionError,ValueError):checks.append(False)
            if all(checks):rules.append({"target":list(k),"row":encode(out)})
            else:unresolved.append({"target":list(k),"normal":encode(out),"field_checks":checks})
    b.r.check_pins(pins)
    b.v.require(prior.digest(b.v.load(base)["payload"])==fb.PIN,"Base unchanged")
    result=dest/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_HYBRID_COMPLETE_PENDING_INDEPENDENT_AUDIT" if len(rules)==8 else "VP05_HYBRID_CHECKPOINT_NOT_PROOF","done":done,"total":7817,"rules":rules,"unresolved":unresolved,"checkpoint":str(ck),"base":str(base),"base_digest":fb.PIN,"stats":stats,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_HYBRID_REPORT",result,flush=True)
if __name__=="__main__":run()
