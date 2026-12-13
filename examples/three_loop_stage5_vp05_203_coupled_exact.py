"""Coupled sector203 IBP screen, exact source generation and modular selection.
Checkpoint after each batch; no fixed matrix/operation cap. Sampled results
are diagnostics only. Exact proof is a separate downstream operation.
"""
import json,time,hashlib,os,collections, sympy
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
    # Regenerate exact input rows before determining coefficient field.
    raw=[];symbols=set()
    for n in nodes:
        s=sources[n["source"]]
        if s["id"]<0:
            b.v.require(s["symmetry_index"]==-s["id"]-1,"Symmetry index")
            row=p.decode(sym[s["symmetry_index"]])
        else:
            k=tuple(s["seed"]);ij=tuple(s["derivative"])
            b.v.require(ij in kernel and f.cov.sector(k)&203==f.cov.sector(k),"IBP scope")
            row=f.p.q.exact_row(k,kernel[ij],*ij)
        row={k:sp.sympify(v) for k,v in o.reduce_row(row,lower).items()}
        for v in row.values():symbols.update(v.free_symbols)
        raw.append(row)
    symbols=sorted(symbols,key=str)
    F=QQ.frac_field(*symbols) if symbols else QQ
    dest=ROOT.parent/"vp05_stage5_203_coupled_exact";dest.mkdir(exist_ok=True)
    fingerprint=hashlib.sha256(json.dumps({"pins":pins,"code":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"sympy":sympy.__version__,"symbols":list(map(str,symbols))},sort_keys=True).encode()).hexdigest()
    ck=dest/("checkpoint_"+fingerprint+".json")
    def digest(x):
        return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    def encode(row):return [[list(k),str(F.to_sympy(v))] for k,v in sorted(row.items())]
    def decode(row):return {tuple(k):F.from_sympy(sp.sympify(v,locals={str(s):s for s in symbols})) for k,v in row}
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    keys=[tuple(n["key"]) for n in nodes]
    seen=set()
    for i,n in enumerate(nodes):
        for h,c in n["deps"]:
            b.v.require(tuple(h) in seen,"Nonchronological dependency")
        seen.add(keys[i])
    # Keep every pivot until final proof; no sampled dependency is assumed exhaustive.
    piv={};done=0
    legacy=dest/"checkpoint_a23d7893fc346b5a58da40e91fe5b3218b5e4614fc2153db3914e2f08f0f8d68.json"
    if ck.exists() or legacy.exists():
        migrating=not ck.exists()
        env=b.v.load(legacy if migrating else ck);s=env["payload"]
        b.v.require(env["sha256"]==digest(s) and s["fingerprint"]==(legacy.stem.removeprefix("checkpoint_") if migrating else fingerprint),"Exact checkpoint digest")
        done=s["done"];piv={tuple(k):decode(r) for k,r in s["pivots"]}
        b.v.require(0<=done<=len(nodes) and len(piv)==done and not set(piv)&masters,"Exact checkpoint scope")
        if migrating:
            b.v.require(done==1013 and set(piv)==set(keys[:done]),"Legacy prefix")
            print("VP05_EXACT_MIGRATION",json.dumps({"done":done}),flush=True)
        else:
            b.v.require(s.get("dynamic_order")==True,"Dynamic checkpoint schema")
        b.v.require(all(r.get(k)==F.one and all(v and (h==k or order(h)<order(k)) for h,v in r.items()) for k,r in piv.items()),"Exact checkpoint triangular")
    def save():
        payload={"fingerprint":fingerprint,"dynamic_order":True,"done":done,"pivots":[[list(k),encode(r)] for k,r in piv.items()]}
        tmp=ck.with_suffix(".tmp")
        with tmp.open("w",encoding="utf-8") as out:json.dump({"payload":payload,"sha256":digest(payload)},out,separators=(",",":"));out.flush();os.fsync(out.fileno())
        os.replace(tmp,ck)
    print("VP05_EXACT_START",json.dumps({"nodes":len(nodes),"symbols":list(map(str,symbols)),"done":done,"checkpoint":str(ck)}),flush=True)
    # Portable exact source export: independent of algebra backend.
    export=dest/("sources_"+fingerprint+".json")
    if not export.exists():
        tmp=export.with_suffix(".tmp")
        with tmp.open("w",encoding="utf-8") as out:json.dump({"fingerprint":fingerprint,"symbols":list(map(str,symbols)),"nodes":nodes,"rows":[[[list(k),str(v)] for k,v in sorted(r.items())] for r in raw]},out,separators=(",",":"))
        os.replace(tmp,export)
    if done:save()
    # Track algebraic complexity independently of wall time.
    last_save=time.monotonic();batch_start=last_save;batch_done=done
    def complexity(row):
        if not symbols:return {"max_numerator_degree":0,"max_denominator_degree":0,"max_coefficient_terms":2}
        return {"max_numerator_degree":max((max(map(sum,v.numer),default=0) for v in row.values()),default=0),"max_denominator_degree":max((max(map(sum,v.denom),default=0) for v in row.values()),default=0),"max_coefficient_terms":max((len(v.numer)+len(v.denom) for v in row.values()),default=0)}
    for i in range(done,len(nodes)):
        if time.monotonic()>=deadline:break
        k=keys[i];row={h:F.from_sympy(v) for h,v in raw[i].items()}
        row={h:v for h,v in row.items() if v}
        # Generic pivot order: retain every exact nonzero coefficient.
        # A new leading column is a valid pivot even if absent in the sampled DAG.
        expected=k
        row,k=dynamic_insert(row,piv,masters,order,F)
        if k is None:
            save()
            raise RuntimeError("Unexpected dependent source at node %d"%i)
        if k in masters:
            save()
            raise RuntimeError("Protected-only exact relation at node %d"%i)
        if k!=expected:
            print("VP05_EXACT_DYNAMIC_PIVOT",json.dumps({"node":i,"expected":expected,"actual":k,"terms":len(row)}),flush=True)
        piv[k]=row;done=i+1
        if done%25==0:
            print("VP05_EXACT_PROGRESS",json.dumps({"done":done,"batch_s":time.monotonic()-batch_start,"batch_rows":done-batch_done,"row_terms":len(row),**complexity(row),"elapsed_s":time.monotonic()-st}),flush=True)
            batch_start=time.monotonic();batch_done=done
        if time.monotonic()-last_save>=120 or done==len(nodes):
            save();last_save=time.monotonic()
    save()
    rules=[];unresolved=[]
    if done==len(nodes):
        for k in sorted(wanted):
            row={k:F.one};out={}
            while row:
                h=max(row,key=order);c=row.pop(h)
                if h not in piv:out[h]=c;continue
                for q,v in piv[h].items():
                    if q==h:continue
                    z=row.get(q,F.zero)-c*v
                    if z:row[q]=z
                    else:row.pop(q,None)
            if not set(out)<=masters|free:
                unresolved.append({"target":list(k),"normal":encode(out),"extra":[list(h) for h in sorted(set(out)-masters-free)]})
                continue
            expr={h:F.to_sympy(v) for h,v in out.items()}
            checks=[]
            for lane in audit["lanes"]:
                rec=next(x for x in lane["records"] if tuple(x["target"])==k)
                try:checks.append(f.p.field_row(expr,tuple(lane["point"]))=={tuple(h):v for h,v in rec["normal"]})
                except (ZeroDivisionError,ValueError):checks.append(False)
            if not all(checks):
                unresolved.append({"target":list(k),"normal":encode(out),"field_checks":checks})
                continue
            rules.append({"target":list(k),"row":encode(out)})
    b.r.check_pins(pins)
    result=dest/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_STAGE5_COUPLED_EXACT_REPLAY_COMPLETE_PENDING_INDEPENDENT_AUDIT" if len(rules)==8 else "VP05_STAGE5_COUPLED_EXACT_CHECKPOINT","done":done,"total":len(nodes),"rules":rules,"unresolved":unresolved,"checkpoint":str(ck),"source_export":str(export),"free_targets":w["free_targets"],"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_EXACT_REPORT",str(result),flush=True)
if __name__=="__main__":run()
