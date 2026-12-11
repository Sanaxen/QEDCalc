"""Exact external symmetry screen of the six undotted quadratic residuals."""
import json,time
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
    st=time.monotonic();deadline=st+540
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
    mm,rows,certs=e.calculate(props,keys,lower,deadline)
    b.v.require(len(mm)==16,"Map scope")
    print("VP05_203_QUADRATIC_ORBIT",json.dumps({"keys":len(keys),"equations":len(rows)}),flush=True)
    # Add orbit identities for auxiliary undotted numerator keys generated
    # by the first batch. The full degree<=2 universe is finite (36 keys).
    seen=set(keys)
    while True:
        new=sorted({k for r in rows for k in r if undotted(k) and degree(k)<=2 and k not in seen and k not in lower})
        if not new:break
        seen.update(new)
        _,extra,proof=e.calculate(props,new,lower,deadline)
        rows.extend(extra);certs.extend(proof)
        print("VP05_203_QUADRATIC_EXPAND",json.dumps({"keys":len(seen),"equations":len(rows)}),flush=True)
    # Independently regenerate every certificate in the same batch order.
    replay_rows=[];replay_certs=[]
    # calculate is deterministic per key; sorting results avoids dependence on batch boundaries.
    _,replay_rows,replay_certs=e.calculate(props,sorted(seen),lower,deadline)
    b.v.require(sorted(map(lambda x:json.dumps(x,sort_keys=True),certs))==sorted(map(lambda x:json.dumps(x,sort_keys=True),replay_certs)),"Orbit replay")
    # Duplicate rows add no information. Reduce lower pinches only by
    # verified pinned rules; all other terms stay explicit unknowns.
    unique={}
    for r in rows:
        rr=reduce_row(r,lower)
        if rr:unique[json.dumps(p.encode(rr),sort_keys=True)]=rr
    eqs=list(unique.values())
    j.check_host()
    if time.monotonic()>deadline:raise TimeoutError("Quadratic budget")
    rules,unknown,known,rank,nrank=e.joint.solve(eqs,masters)
    b.v.require(rank==nrank,"Candidate-only relation requires review")
    accepted={k:r for k,r in rules.items() if k in targets}
    b.r.check_pins(pins);j.check_host();ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_QUADRATIC_EXTERNAL_NOT_RETENTION","targets":[list(k) for k in sorted(targets)],"orbit_keys":[list(k) for k in sorted(seen)],"maps":[[str(x) for x in mp] for mp in mm],"certificates":certs,"equations":[p.encode(r) for r in eqs],"unknowns":[list(k) for k in unknown],"rank":rank,"unknown_rank":nrank,"rules":[[list(k),p.encode(r)] for k,r in sorted(accepted.items())],"analytic_replay_verified":True,"production_inserted":False,"promotion_ready":False,"full_closure_proven":False,"evidence":pins})
    print("VP05_203_QUADRATIC_EXTERNAL_REPORT",path,flush=True)
    print("VP05_STAGE5_203_QUADRATIC_EXTERNAL_NOT_RETENTION",json.dumps({"maps":len(mm),"orbit_keys":len(seen),"equations":len(eqs),"unknowns":len(unknown),"rank":rank,"resolved":len(accepted),"targets":6,"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
