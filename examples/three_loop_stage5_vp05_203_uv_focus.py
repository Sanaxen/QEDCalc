"""Two-field targeted exploration of the final U,V coordinates.
Reuse the pinned original coupled echelon, retaining its original order and
lower rules. New sources/delta are separate; sampled output is not a proof.
"""
import collections
import hashlib
import json
import os
import time
from pathlib import Path

from examples.three_loop_stage5_vp05_203_audited_integration import FREE, load_pin, require

RECEIPT_SHA="1382d7a310b57b04c0b6a5541bb7480cc30af7db51daa1a8a1d3a79d0e47b6db"
BOUNDS=(11,6,6)
FRONTIER_LIMIT=2048
CHECKPOINT_INTERVAL=100

def digest(value):
    h=hashlib.sha256()
    for chunk in json.JSONEncoder(sort_keys=True,separators=(",",":")).iterencode(value):
        h.update(chunk.encode())
    return h.hexdigest()

def projection(piv, free, order, prime):
    """Exact field projection onto explicitly free columns, not a structural
    reachability approximation. Other free columns project to zero."""
    a,b=sorted(free)
    require(not (set(piv)&free),"Free coordinate already pivoted")
    values={a:(1,0),b:(0,1)}
    for k in sorted(piv,key=order):
        u=v=0
        for h,c in piv[k].items():
            if h==k:continue
            x,y=values.get(h,(0,0))
            u-=c*x;v-=c*y
        if u%prime or v%prime:values[k]=(u%prime,v%prime)
    return values

def insert(row,piv,masters,order,prime):
    row=dict(row)
    while row:
        k=max(row,key=order);c=row[k]
        if k in masters:
            return None,row
        if k not in piv:
            scale=pow(c,-1,prime)
            return k,{h:v*scale%prime for h,v in row.items()}
        for h,v in piv[k].items():
            n=(row.get(h,0)-c*v)%prime
            if n:row[h]=n
            else:row.pop(h,None)
    return None,{}

def normal(k,piv,order,prime):
    row={k:1};out={}
    while row:
        h=max(row,key=order);c=row.pop(h)
        if h not in piv:out[h]=c;continue
        for q,v in piv[h].items():
            if q==h:continue
            n=(row.get(q,0)-c*v)%prime
            if n:row[q]=n
            else:row.pop(q,None)
    return out

def enc(row):
    return [[list(k),v] for k,v in sorted(row.items())]

def run():
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    g,f,o,a,b,j,p,sp=w.g,w.f,w.o,w.a,w.b,w.j,w.p,w.sp
    start=time.monotonic();deadline=start+7140
    receipt=w.ROOT.parent/"vp05_stage5_203_audited_integration"/"report_1797640964525703800.json"
    rec=load_pin(receipt,RECEIPT_SHA)
    require(rec["status"]=="VP05_EIGHT_AUDITED_RULES_DIAGNOSTIC_INTEGRATION_NOT_RETENTION" and
            {tuple(k) for k in rec["remaining_free_targets"]}==FREE and
            all(x["symmetry_residuals"]["rank_after"]==2 and x["symmetry_checks"]["candidate_only_after"]==40 for x in rec["lanes"]),"Integration scope")
    pins=dict(rec["evidence"]);pins[str(receipt)]=RECEIPT_SHA;b.r.check_pins(pins)
    src=load_pin(g.SOURCE,g.SHA);boundary=load_pin(j.s.lower.SOURCE,j.s.lower.SHA)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    rs=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    require(len(masters)==63 and len(rs)==2 and rs[0]==rs[1] and len(rs[0])==10 and FREE<=rs[0] and not masters&rs[0],"Scope")
    targets=rs[0]
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    lower={}
    def add(k,r):
        require(set(r)<=masters,"Lower rule support")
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
    ck=Path(audit["checkpoint"]);print("VP05_UV_LOAD",str(ck),flush=True)
    env=b.v.load(ck);saved=env["payload"]
    base_sha=digest(saved)
    require(base_sha==env["sha256"]==audit["checkpoint_payload_sha256"] and saved["done"]==77500 and saved["round"]==3 and len(saved["refs"])==437483,"Base checkpoint scope")
    refs=[(tuple(k),tuple(ij)) for k,ij in saved["refs"][:77500]]
    seen=set(refs);require(len(seen)==len(refs),"Base reference duplication")
    points=f.p.old.POINTS;piv=[];projected=[]
    require(len(saved["pivots"])==len(points)==2,"Lanes")
    for i,pt in enumerate(points):
        prime=pt[0]
        raw=saved["pivots"][i]
        lane={tuple(k):{tuple(h):v for h,v in r} for k,r in raw}
        require(len(lane)==len(raw)==67408 and set(lane)&targets==targets-FREE and not set(lane)&masters and
                not any(x["candidate_only"] for x in saved["relations"][i]),"Base pivot scope")
        require(all(r.get(k)==1 and all(0<v<prime and (h==k or order(h)<order(k)) for h,v in r.items()) for k,r in lane.items()),"Base triangularity")
        require(audit["lanes"][i]["point"]==rec["lanes"][i]["point"]==list(pt),"Point")
        for x in audit["lanes"][i]["records"]:
            require(normal(tuple(x["target"]),lane,order,prime)=={tuple(k):v for k,v in x["normal"]},"Base normal mismatch")
        piv.append(lane);projected.append(projection(lane,FREE,order,prime))
    del env,saved,raw
    def scope(k):
        return f.cov.sector(k)&203==f.cov.sector(k) and f.p.q.scope(k,*BOUNDS)
    def weight(k):
        vals=[r.get(k,(0,0)) for r in projected]
        return sum(bool(u)+bool(v) for u,v in vals)
    # Prefer linked columns whose normal forms depend on U/V at both points,
    # then lower seed complexity. Include U,V explicitly.
    linked=set(projected[0])|set(projected[1])
    ranked=sorted(linked-FREE,key=lambda k:(-weight(k),sum(abs(v) for v in k),k))
    frontier=sorted(FREE)+ranked[:FRONTIER_LIMIT]
    proposals=collections.Counter()
    dest=w.ROOT.parent/"vp05_stage5_203_uv_focus";dest.mkdir(exist_ok=True)
    fp=digest({"base":base_sha,"receipt":RECEIPT_SHA,"bounds":BOUNDS,"limit":FRONTIER_LIMIT,"code":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    path=dest/f"checkpoint_{fp}.json"
    for k in frontier:
        if time.monotonic()>=deadline:raise TimeoutError("Frontier construction")
        if f.cov.sector(k)&203!=f.cov.sector(k):continue
        for seed,ijs in f.inverse.inverse_seeds(k,kernel).items():
            if not scope(seed):continue
            for ij in ijs:
                ref=seed,ij
                if ref not in seen:proposals[ref]+=weight(k)*(10 if k in FREE else 1)
    ordered=sorted(proposals,key=lambda x:(-proposals[x],sum(abs(v) for v in x[0]),x))
    print("VP05_UV_FRONTIER",json.dumps({"bounds":BOUNDS,"linked":len(linked),"selected":len(frontier),"proposals":len(ordered),"checkpoint":str(path),"elapsed_s":time.monotonic()-start}),flush=True)
    qdigest=digest(ordered)
    done=0;delta=[{},{}];relations=[[],[]]
    if path.exists():
        env=b.v.load(path);s=env["payload"]
        require(digest(s)==env["sha256"] and s["fingerprint"]==fp and s["queue_sha256"]==qdigest,"Delta integrity")
        done=s["done"];require(0<=done<=len(ordered),"Delta progress")
        relations=s["relations"]
        require(len(s["pivots"])==len(relations)==2,"Delta lanes")
        for i,pt in enumerate(points):
            d={tuple(k):{tuple(h):v for h,v in row} for k,row in s["pivots"][i]}
            require(len(d)==len(s["pivots"][i])<=done and not set(d)&(set(piv[i])|masters) and all(r.get(k)==1 and all(0<v<pt[0] and (h==k or order(h)<order(k)) for h,v in r.items()) for k,r in d.items()),"Delta pivot scope")
            piv[i].update(d);delta[i]=d
    def state():
        results=[]
        for lane,pt in zip(piv,points):
            normals={k:normal(k,lane,order,pt[0]) for k in sorted(FREE)}
            results.append({"point":list(pt),"targets":[{"target":list(k),"normal":enc(r),"candidate_only":set(r)<=masters} for k,r in normals.items()]})
        return results
    def save():
        s={"fingerprint":fp,"queue_sha256":qdigest,"done":done,"pivots":[[[list(k),enc(r)] for k,r in sorted(d.items())] for d in delta],"relations":relations}
        tmp=path.with_suffix(".tmp")
        with tmp.open("w",encoding="utf-8") as out:
            json.dump({"payload":s,"sha256":digest(s)},out,separators=(",",":"));out.flush();os.fsync(out.fileno())
        os.replace(tmp,path)
        st=state()
        print("VP05_UV_PROGRESS",json.dumps({"done":done,"queued":len(ordered),"added_ranks":[len(d) for d in delta],"candidate_only":[sum(t["candidate_only"] for t in x["targets"]) for x in st],"elapsed_s":time.monotonic()-start}),flush=True)
        return st
    current=save()
    def resolved(st):return all(all(t["candidate_only"] for t in x["targets"]) for x in st)
    while done<len(ordered) and time.monotonic()<deadline and not any(relations) and not resolved(current):
        k,ij=ordered[done]
        raw=o.reduce_row(f.p.q.exact_row(k,kernel[ij],*ij),lower)
        # Compute both trial insertions before committing either lane.
        trial=[insert(f.p.field_row(raw,pt),piv[i],masters,order,pt[0]) for i,pt in enumerate(points)]
        for i,(lead,row) in enumerate(trial):
            if lead is not None:piv[i][lead]=row;delta[i][lead]=row
            elif row:relations[i].append({"source":done,"row":enc(row)})
        done+=1
        if done%CHECKPOINT_INTERVAL==0 or any(relations) or any(lead in FREE for lead,row in trial):
            current=save()
    current=save()
    b.r.check_pins(pins)
    result=dest/f"report_{time.time_ns()}.json"
    j.cov.save_report(result,{"status":"VP05_UV_FOCUSED_MODULAR_NOT_PROOF","base_payload_sha256":base_sha,"checkpoint":str(path),"bounds":list(BOUNDS),
        "queue_sha256":qdigest,"consumed_sources":[[list(k),list(ij)] for k,ij in ordered[:done]],"completed":done,"queued":len(ordered),"lanes":current,
        "protected_relations":relations,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_UV_FOCUS_REPORT",result,flush=True)

if __name__=="__main__":run()
