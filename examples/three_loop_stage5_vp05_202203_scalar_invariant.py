"""Scalar factorization and invariant equivalence; no parent closure claim."""
import json,time
from examples import three_loop_stage5_vp05_202203_scalar_structure as s
b=s.b; m=s.m; sp=s.sp; p=s.p; cov=s.cov
ROOT=s.ROOT.parent/"vp05_stage5_202203_scalar_invariant"
SOURCE=s.ROOT/"report_1796808670155392900.json"
SHA="5618fdaa9a53b663e3eb40a2aa0a65a35de7ea07c7c325103848af4d217d9a03"
M201=(1,0,0,1,0,0,1,1,0,0,0,0)
def signature(key,props):
    g=s.geometry(key,props)
    if len(g["factors"])!=1 or len(g["relations"])!=1 or g["rank"]!=3:return None
    f=g["factors"][0]; rel=g["relations"][0]
    if not f["scalar_factorization"] or len(f["remaining_lines"])!=3:return None
    co=list(map(sp.sympify,rel["coefficients"]))
    if sorted(map(abs,co))!=[0,1,1,1] or co[g["lines"].index(f["tadpole_line"])]!=0:return None
    if abs(sp.sympify(f["determinant"]))!=1:return None
    ext=sp.sympify(rel["external_shift"],locals={str(x):x for x in m.old.MOM})
    u,v=m.old.MOM[3:5]; a=ext.coeff(u); c=ext.coeff(v)
    if sp.expand(ext-a*u-c*v)!=0:return None
    invariant=sp.cancel(a*a*m.old.dot(3,3)+2*a*c*m.old.dot(3,4)+c*c*m.old.dot(4,4))
    return {"tadpole":[f["tadpole_mass"],f["tadpole_power"]],
            "core":sorted([mass,power] for mass,power in zip(f["remaining_masses"],f["remaining_powers"])),
            "external_shift":str(ext),"invariant":str(invariant),"geometry":g}
def equivalent(a,c):
    return a is not None and c is not None and a["tadpole"]==c["tadpole"] and a["core"]==c["core"] and sp.cancel(sp.sympify(a["invariant"])-sp.sympify(c["invariant"]))==0
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    report=b.v.load(SOURCE);pins.update(report["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(report["status"]=="VP05_STAGE5_SCALAR_STRUCTURE_NOT_RETENTION" and report["integrated_rule_count"]==137 and len(report["remaining"])==32,"Source scope")
    boundary=b.v.load(s.lower.SOURCE)
    b.v.require(pins.get(str(s.lower.SOURCE))==s.lower.SHA,"Boundary pin")
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63 and M201 in candidates,"Candidate scope")
    props=m.old.build_family_spec("VP05_full").propagators
    b.v.require(m.old.digest(m.old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    rules={tuple(k):s.lower.decode(v) for k,v in report["integrated_rules"]}
    b.v.require(len(rules)==137 and all(set(v)<=candidates for v in rules.values()),"Pinned rule inventory")
    a,c=s.local.TARGETS[75],s.local.TARGETS[139]
    proof=s.identity.affine_match(a,c,props,deadline)
    b.v.require(proof is not None and proof==report["cross_affine"],"Cross affine replay")
    b.v.require(report["new_relations"]==[[list(c),[[list(a),"1"]]]],"Cross rule scope")
    signatures=[signature(k,props) for k in (a,c,M201)]
    ok=equivalent(signatures[0],signatures[2]) and equivalent(signatures[1],signatures[2])
    new={}
    if ok:
        for k in (a,c):
            b.v.require(k not in rules and k not in candidates,"New rule collision")
            new[k]={M201:sp.S.One}
            s.lower.add(rules,k,new[k],candidates)
    checks=s.prev.apply(report["final_checks"],new,candidates)
    remaining=s.joint.count_residuals(checks,candidates)
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)]
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_SCALAR_INVARIANT_NOT_RETENTION","equivalent":ok,"signatures":signatures,"cross_affine":proof,
             "integrated_rule_count":len(rules),"integrated_rules":[[list(k),p.encode(v)] for k,v in sorted(rules.items())],
             "new_rules":[[list(k),p.encode(v)] for k,v in sorted(new.items())],"remaining":[[list(k),n] for k,n in sorted(remaining.items())],
             "ready":ready,"final_checks":checks,"basis_completeness_proven":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_SCALAR_INVARIANT",json.dumps({"signatures":signatures,"equivalent":ok}),flush=True)
    print("VP05_SCALAR_INVARIANT_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"equivalent":ok,"integrated":len(rules),"residuals":len(remaining),"ready":ready,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
