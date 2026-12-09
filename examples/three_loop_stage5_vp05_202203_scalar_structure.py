"""Audit the remaining scalar obstructions without assuming basis completeness."""
import json,time,itertools
from pathlib import Path
from examples import three_loop_stage5_vp05_202203_lower_local as local
prev=local.prev;joint=local.joint;prior=local.prior;m=local.m;b=local.b;p=local.p;sp=local.sp;cov=local.cov;pilot=local.pilot;lower=local.lower;identity=local.identity
ROOT=local.ROOT.parent/"vp05_stage5_202203_scalar_structure"
SOURCE=local.ROOT/"report_1796807279007012400.json"
SHA="a61c8f1cdaa9e214dbac816adf29834aa250dc0c2e4756e9208cccc25d495cca"
def geometry(k,props):
    lines=[i for i,x in enumerate(k) if x>0]
    mom=[b.f.a.momentum(props[i]) for i in lines]
    loops=m.old.MOM[:3]
    A=sp.Matrix([[v.coeff(x) for x in loops] for v in mom])
    shifts=sp.Matrix([sp.expand(v-sum(v.coeff(x)*x for x in loops)) for v in mom])
    null=A.T.nullspace()
    factors=[]
    for j,i in enumerate(lines):
        keep=[h for h in range(len(lines)) if h!=j]
        if A.rank()!=3 or A[keep,:].rank()!=2:continue
        pair=next((t for t in itertools.combinations(keep,2) if A[list(t),:].rank()==2),None)
        if pair is None:continue
        order=[*pair,j];B=A[order,:]
        if abs(B.det())!=1:continue
        # Use three independent propagator momenta as integration coordinates.
        mapping=(B.inv()*(sp.Matrix(loops)-shifts[order,:])).applyfunc(sp.expand)
        transformed=[sp.expand(v.subs(dict(zip(loops,mapping)),simultaneous=True)) for v in mom]
        if transformed[j]!=loops[2] or any(transformed[h].has(loops[2]) for h in keep):continue
        factors.append({"tadpole_line":i+1,"tadpole_mass":props[i].mass,"tadpole_power":k[i],"remaining_lines":[lines[h]+1 for h in keep],"remaining_momenta":[str(transformed[h]) for h in keep],"remaining_masses":[props[lines[h]].mass for h in keep],"remaining_powers":[k[lines[h]] for h in keep],"mapping":[str(x) for x in mapping],"determinant":str(B.det()),"scalar_factorization":all(x>=0 for x in k)})
    return {"rank":A.rank(),"lines":[i+1 for i in lines],"relations":[{"coefficients":[str(x) for x in u],"external_shift":str(sp.expand((u.T*shifts)[0]))} for u in null],"factors":factors}
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    local_report=b.v.load(SOURCE);pins.update(local_report["evidence"]);b.r.check_pins(pins)
    b.v.require(local_report["status"]=="VP05_STAGE5_202203_LOWER_LOCAL_NOT_RETENTION" and len(local_report["remaining"])==33,"Local report scope")
    b.v.require(pins.get(str(local.SOURCE))==local.SHA,"Identity report pin")
    report=b.v.load(local.SOURCE)
    boundary=b.v.load(lower.SOURCE)
    b.v.require(pins.get(str(lower.SOURCE))==lower.SHA,"Boundary pin")
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidates")
    # Reconstruct rule inventory from pinned sources, not trust unpinned rules.json.
    rules={}
    base=b.v.load(pilot.SOURCE)
    b.v.require(pins.get(str(pilot.SOURCE))==pilot.SHA,"Base rule pin")
    for item in base["records"]:
        b.v.require(pins.get(item["source"])==item["source_sha256"],"Base rule source")
        lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    dot=m.dot
    for root in (dot.ROOT,dot.r.ROOT,dot.s.ROOT):
        path=root/"summary.json";b.v.require(str(path) in pins,"Analytic pin")
        for item in b.v.load(path)["results"]:
            lower.add(rules,item["integral"],{j:v for j,v in zip((m.BASE,m.MASTER),map(sp.sympify,item["coefficients"])) if v!=0},candidates)
    for n,vals in enumerate(dot.scalar.coefficients(6)):
        k=list(m.BASE);k[4]=-n
        lower.add(rules,k,{j:v for j,v in zip((m.BASE,m.MASTER),vals) if v!=0},candidates)
    ip=lower.review.SOURCE;b.v.require(pins.get(str(ip))==lower.review.SHA,"Inverse pin")
    for item in b.v.load(ip)["inverse_rules"]:lower.add(rules,item["integral"],lower.decode(item["remainder"]),candidates)
    rules={k:{j:sp.cancel(v) for j,v in row.items() if v!=0} for k,row in rules.items()}
    b.v.require(len(rules)==110,"Rule count")
    for report_path,root in ((prior.res.SOURCE,prior.prev.ROOT),(prior.mass.SOURCE,prior.last.ROOT)):
        b.v.require(str(report_path) in pins,"Certificate report pin")
        for job in b.v.load(report_path)["jobs"]:
            for item in job["results"]:
                paths=[Path(k) for k,h in pins.items() if h==item["certificate_sha256"] and Path(k).parent==root]
                b.v.require(len(paths)==1 and item["exact_identity_verified"],"Proof pin")
                cert=b.v.load(paths[0]);b.v.require(cert["target"]==item["target"] and cert["remainder"]==item["remainder"],"Proof scope")
                lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
        if root==prior.prev.ROOT:
            b.v.require(str(prior.last.SOURCE) in pins,"Residual analytic pin")
            for item in b.v.load(prior.last.SOURCE)["analytic_rules"]:lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(pins.get(str(prior.SOURCE))==prior.SHA,"Massless report pin")
    item=b.v.load(prior.SOURCE)["result"];path=prior.mass.ROOT/"target.json"
    b.v.require(pins.get(str(path))==item["certificate_sha256"] and item["exact_identity_verified"],"Massless proof pin")
    cert=b.v.load(path);b.v.require(cert["target"]==item["target"] and cert["remainder"]==item["remainder"],"Massless proof scope")
    lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(len(rules)==135,"Rule count")
    path=prior.ROOT/"rules.json";saved=b.v.load(path)
    b.v.require(saved["rules"]==[[list(k),p.encode(v)] for k,v in sorted(rules.items())] and saved["candidates"]==[list(k) for k in sorted(candidates)],"Consolidated rule replay")
    pins[str(path)]=b.v.digest(path)
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")


    b.v.require(len(report["rules"])==1,"Identity count")
    for k,row in report["rules"]:
        key=tuple(k);rr=lower.decode(row)
        b.v.require(len(rr)==1 and next(iter(rr.values()))==1,"Affine rule scope")
        dest=next(iter(rr));proof=identity.affine_match(key,dest,props,deadline)
        record=next(x for x in report["records"] if x["target"]==k)
        b.v.require(proof is not None and proof in record["matches"],"Affine rule replay")
        lower.add(rules,key,rr,candidates)
    b.v.require(len(rules)==136,"Integrated rules")
    b.v.require({tuple(k) for k,n in report["remaining"] if cov.sector(k) not in (202,203)}==set(local.TARGETS.values()),"Target scope")

    job=next(x for x in local_report["jobs"] if x["sector"]==201)
    item=job["result"];path=local.ROOT/"sec201_target.json"
    b.v.require(item["exact_identity_verified"] and pins.get(str(path))==item["certificate_sha256"],"201 proof pin")
    cert=b.v.load(path)
    b.v.require(cert["target"]==item["target"] and cert["remainder"]==item["remainder"] and cert["sector"]==201,"201 proof scope")
    lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(len(rules)==137,"Integrated rules")
    focus=[local.TARGETS[75],local.TARGETS[139]]
    b.v.require({tuple(k) for k,n in local_report["remaining"] if cov.sector(k) not in (202,203)}==set(focus),"Residual scope")
    cross=identity.affine_match(focus[0],focus[1],props,deadline)
    inventory=[];new={}
    for k in focus:
        geo=geometry(k,props);matches=[]
        for dst in sorted(candidates|set(rules)):
            if time.monotonic()>=deadline:raise TimeoutError("Structure budget")
            if dst==k:continue
            proof=identity.affine_match(k,dst,props,deadline)
            if proof:
                rr=rules.get(dst,{dst:sp.S.One})
                b.v.require(set(rr)<=candidates,"Candidate support")
                matches.append({"proof":proof,"remainder":p.encode(rr)})
                if k not in new:new[k]=rr
        record={"target":list(k),"sector":cov.sector(k),"geometry":geo,"matches":matches,"same_sector_candidates":[list(x) for x in sorted(candidates) if cov.sector(x)==cov.sector(k)]}
        inventory.append(record);print("VP05_SCALAR_STRUCTURE",json.dumps(record),flush=True)
    if cross:
        if focus[0] in new and focus[1] not in new:new[focus[1]]=new[focus[0]]
        elif focus[1] in new and focus[0] not in new:new[focus[0]]=new[focus[1]]
        elif not any(k in new for k in focus):new[focus[1]]={focus[0]:sp.S.One}
    # A relation between two noncandidates is not a candidate-only rule.
    checks=prev.apply(local_report["final_checks"],new,candidates)
    remaining=joint.count_residuals(checks,candidates)
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)]
    candidate_geometry=[{"target":list(k),"sector":cov.sector(k),"geometry":geometry(k,props)} for k in sorted(candidates) if sum(x>0 for x in k)==4]
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_SCALAR_STRUCTURE_NOT_RETENTION","integrated_rule_count":len(rules),"integrated_rules":[[list(k),p.encode(v)] for k,v in sorted(rules.items())],"records":inventory,"cross_affine":cross,"candidate_geometry":candidate_geometry,"new_relations":[[list(k),p.encode(v)] for k,v in sorted(new.items())],"remaining":[[list(k),n] for k,n in sorted(remaining.items())],"ready":ready,"final_checks":checks,"basis_completeness_proven":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_SCALAR_STRUCTURE_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"integrated":len(rules),"cross_equivalent":cross is not None,"relations":len(new),"residuals":len(remaining),"ready":ready,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
