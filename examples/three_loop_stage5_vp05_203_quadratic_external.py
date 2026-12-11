"""Exact external symmetry screen of the six undotted quadratic residuals."""
import json,time,hashlib,os,sys
from pathlib import Path
from examples import three_loop_stage5_vp05_203_linear_integration as integ
e=integ.e;s=e.s;a=e.a;b=e.b;j=e.j;p=e.p;sp=e.sp
ROOT=integ.ROOT.parent/"vp05_stage5_203_quadratic_external"
SOURCE=integ.ROOT/"report_1796961054650187600.json"
SHA="17ed92b5af7a635d10bda881e82e08d79fccb4dd8bf6bc2ab84d6e1a6900de9b"

def degree(k):return sum(-n for n in k if n<0)
def undotted(k):return tuple(max(n,0) for n in k)==s.BASE

def reduce_row(row,lower):
    out={}
    for k,c in row.items():a.add(out,lower.get(k,{k:sp.S.One}),c)
    return out

def run():
    st=time.monotonic();deadline=st+7140
    j.check_host();b.r.check_pins({str(SOURCE):SHA})
    src=b.v.load(SOURCE);pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_203_LINEAR_INTEGRATION_NOT_RETENTION" and src["analytic_replay_verified"] and not src["production_inserted"] and len(src["exact_rules"])==9,"Source scope")
    b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA and pins.get(str(integ.SOURCE))==integ.SHA,"Source pins")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==11,"Residual scope")
    residual=residuals[0];targets={k for k in residual if undotted(k) and degree(k)==2}
    b.v.require(len(targets)==6,"Quadratic scope")
    lower={}
    def add_rule(k,r,origin):
        b.v.require(set(r)<=masters,"Rule RHS support: "+origin+" "+str(k))
        if k in masters:
            # Only a literal identity can safely be discarded. A nontrivial
            # relation among protected candidates needs independent review.
            delta={k:sp.S.One}
            a.add(delta,r,-1)
            print("VP05_203_PROTECTED_RULE",json.dumps({"origin":origin,"target":list(k),"row":p.encode(r),"identity":not delta}),flush=True)
            b.v.require(not delta,"Nontrivial protected rule: "+origin+" "+str(k))
            return
        if k in lower:s.l.moments.require_equal(lower[k],r,"Overlap "+origin)
        else:lower[k]=r
    for x in src["exact_rules"]:
        add_rule(tuple(x["target"]),p.decode(x["row"]),"cumulative")
    oldpath=e.joint.pa.ROOT/"report_1796816194363796400.json"
    b.v.require(str(oldpath) in pins,"Prior rule pin")
    for k,v in b.v.load(oldpath)["integrated_rules"]:
        k=tuple(k);r=e.joint.pa.s.lower.decode(v)
        add_rule(k,r,"parent_affine")
    # Recover all five exact linear solutions, including two auxiliary keys.
    ext=b.v.load(integ.SOURCE)
    linear,unknown,_,rank,nrank=e.joint.solve([p.decode(r) for r in ext["equations"]],masters)
    b.v.require(rank==nrank==5 and len(linear)==5,"Linear replay")
    for k,r in linear.items():
        add_rule(k,r,"linear_replay")
    b.v.require(not set(lower)&masters and all(set(r)<=masters for r in lower.values()),"Rule support")
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    # Include protected quadratic candidates in the orbit equations, not
    # as unknowns. This avoids discarding equations starting at a master.
    keys=sorted(targets|{k for k in masters if undotted(k) and degree(k)==2})
    # Separate per-key generation and replay checkpoints. Bind them to
    # all pinned inputs, exact lower rules, master basis and implementation.
    ROOT.mkdir(exist_ok=True)
    modules=[sys.modules[__name__],e,e.joint,s,a,b,j,p,integ]
    fingerprint=hashlib.sha256(json.dumps({
        "pins":pins,"masters":sorted(masters),"targets":sorted(targets),
        "lower":[[list(k),p.encode(r)] for k,r in sorted(lower.items())],
        "code":{m.__name__:hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in modules},
        "sympy":sp.__version__
    },sort_keys=True).encode()).hexdigest()
    checkpoint=ROOT/("checkpoint_"+fingerprint)
    checkpoint.mkdir(exist_ok=True)
    def digest(obj):
        return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    def per_key(key,phase):
        j.check_host()
        if time.monotonic()>deadline:raise TimeoutError("Quadratic checkpoint budget")
        path=checkpoint/(phase+"_"+"_".join(map(str,key))+".json")
        if path.exists():
            saved=b.v.load(path);payload=saved["payload"]
            b.v.require(saved["sha256"]==digest(payload) and payload["fingerprint"]==fingerprint and payload["key"]==list(key) and payload["phase"]==phase,"Checkpoint integrity")
        else:
            maps,rr,cc=e.calculate(props,[key],lower,deadline)
            b.v.require(len(maps)==16,"Map scope")
            payload={"fingerprint":fingerprint,"key":list(key),"phase":phase,
                     "maps":[[str(x) for x in mp] for mp in maps],
                     "rows":[p.encode(r) for r in rr],"certificates":cc}
            temp=path.with_suffix(".tmp")
            with temp.open("w",encoding="utf-8") as stream:
                json.dump({"payload":payload,"sha256":digest(payload)},stream,sort_keys=True)
                stream.flush();os.fsync(stream.fileno())
            os.replace(temp,path)
        b.v.require(len(payload["maps"])==16 and len(payload["rows"])==len(payload["certificates"]),"Checkpoint scope")
        return payload
    seen=set();pending=set(keys);rows=[];certs=[]
    while pending:
        key=min(pending);pending.remove(key)
        payload=per_key(key,"generate")
        rr=[p.decode(r) for r in payload["rows"]]
        rows.extend(rr);certs.extend(payload["certificates"]);seen.add(key)
        pending.update(k for r in rr for k in r if undotted(k) and degree(k)<=2 and k not in seen and k not in lower)
        print("VP05_203_QUADRATIC_CHECKPOINT",json.dumps({"phase":"generate","keys":len(seen),"pending":len(pending),"equations":len(rows)}),flush=True)
    for i,key in enumerate(sorted(seen),1):
        first=per_key(key,"generate");second=per_key(key,"replay")
        b.v.require(all(first[k]==second[k] for k in ("maps","rows","certificates")),"Independent orbit replay")
        print("VP05_203_QUADRATIC_CHECKPOINT",json.dumps({"phase":"replay","done":i,"total":len(seen)}),flush=True)
    _,_,mm=e.maps(props)
    b.v.require(len(mm)==16,"Map scope")
    # Duplicate rows add no information. Reduce lower pinches only by
    # verified pinned rules; all other terms stay explicit unknowns.
    unique={}
    for r in rows:
        rr=reduce_row(r,lower)
        if rr:unique[json.dumps(p.encode(rr),sort_keys=True)]=rr
    eqs=list(unique.values())
    j.check_host()
    if time.monotonic()>deadline:raise TimeoutError("Quadratic budget")
    print("VP05_203_QUADRATIC_SOLVE",json.dumps({"equations":len(eqs),"columns":len(set().union(*(set(r) for r in eqs)))}),flush=True)
    rules,unknown,known,rank,nrank=e.joint.solve(eqs,masters)
    b.v.require(rank==nrank,"Candidate-only relation requires review")
    accepted={k:r for k,r in rules.items() if k in targets}
    b.r.check_pins(pins);j.check_host();ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_QUADRATIC_EXTERNAL_NOT_RETENTION","targets":[list(k) for k in sorted(targets)],"orbit_keys":[list(k) for k in sorted(seen)],"maps":[[str(x) for x in mp] for mp in mm],"certificates":certs,"equations":[p.encode(r) for r in eqs],"unknowns":[list(k) for k in unknown],"rank":rank,"unknown_rank":nrank,"rules":[[list(k),p.encode(r)] for k,r in sorted(accepted.items())],"analytic_replay_verified":True,"production_inserted":False,"promotion_ready":False,"full_closure_proven":False,"evidence":pins})
    print("VP05_203_QUADRATIC_EXTERNAL_REPORT",path,flush=True)
    print("VP05_STAGE5_203_QUADRATIC_EXTERNAL_NOT_RETENTION",json.dumps({"maps":len(mm),"orbit_keys":len(seen),"equations":len(eqs),"unknowns":len(unknown),"rank":rank,"resolved":len(accepted),"targets":6,"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
