"""Read-only round03 residual audit and exact affine identity substitution."""
import collections,json,time
from pathlib import Path
from examples import three_loop_stage5_vp05_202203_joint as joint
from examples import three_loop_vp05_residual_identity as identity
prior=joint.prior;m=joint.m;b=joint.b;p=joint.p;sp=joint.sp;cov=joint.cov;front=joint.front;pilot=joint.pilot;lower=joint.lower
ROOT=joint.ROOT.parent/"vp05_stage5_202203_lower_identity"
SOURCE=joint.ROOT/"round03.json"
def apply(checks,rules,candidates):
    out=[]
    for point,check in zip(p.old.POINTS,checks):
        result=[]
        for item in check:
            row={}
            for k,c in item["remainder"]:
                k=tuple(k)
                for j,v in p.field_row(rules.get(k,{k:sp.S.One}),point).items():
                    row[j]=(row.get(j,0)+c*v)%point[0]
            row={k:c for k,c in row.items() if c}
            result.append({"target":item["target"],"candidate_only":set(row)<=candidates,"remainder":[[list(k),c] for k,c in sorted(row.items())]})
        out.append(result)
    return out
def run():
    start=time.monotonic();deadline=start+540
    pins={str(joint.SOURCE):joint.SHA};b.r.check_pins(pins)
    data=b.v.load(joint.SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    b.v.require(data["status"]=="VP05_STAGE5_202203_FRONTIER_NOT_RETENTION","Prior report")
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
    for report,root in ((prior.res.SOURCE,prior.prev.ROOT),(prior.mass.SOURCE,prior.last.ROOT)):
        b.v.require(str(report) in pins,"Certificate report pin")
        for job in b.v.load(report)["jobs"]:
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

    # The interrupted run never emitted a final hash. Establish a local pin
    # and check against observed log scope, not an independently supplied SHA.
    pins[str(SOURCE)]=b.v.digest(SOURCE)
    saved=b.v.load(SOURCE);stats=saved["stats"]
    expected={"75":1,"139":1,"195":1,"201":1,"202":16,"203":15}
    b.v.require(saved["source_sha256"]==joint.SHA and stats["round"]==3 and stats["rows"]==5460 and stats["ready"]==[1,1] and stats["residual_sectors"]==expected and stats["dynamic_rules"]==1796 and stats["candidate_relations"]==[0,0],"Round03 log scope")
    targets=[k for j in data["jobs"] for k in j["diagnostic_targets"]]
    checks=[front.align_targets(c,list(map(tuple,targets))) for c in saved["checks"]]
    count=joint.count_residuals(checks,candidates)
    b.v.require({str(k):v for k,v in collections.Counter(cov.sector(k) for k in count).items()}==expected,"Residual inventory")
    sources=saved["sources"]
    seen=set()
    for i,ref in enumerate(sources):
        k=tuple(ref["seed"]);ij=tuple(ref["operator"])
        b.v.require(ref["index"]==i and ij in kernel and cov.sector(k)&203==cov.sector(k) and p.q.scope(k,8,6,2) and (k,ij) not in seen,"Source scope")
        seen.add((k,ij))
    b.v.require(len(seen)==5460,"Source count")
    focus=sorted(k for k in count if cov.sector(k) in (75,139,195,201))
    b.v.require(len(focus)==4,"Lower residual count")
    records=[];new={}
    for k in focus:
        rank=identity.rank_certificate(k,props)
        matches=[]
        for dest in sorted(set(rules)|candidates):
            if time.monotonic()>=deadline:raise TimeoutError("Affine deadline")
            if dest==k or identity.signature(k,props)!=identity.signature(dest,props):continue
            proof=identity.affine_match(k,dest,props,deadline)
            if proof:
                row=rules.get(dest,{dest:sp.S.One})
                b.v.require(set(row)<=candidates,"Affine destination support")
                matches.append(proof)
                if k in new:b.v.require(new[k]==row,"Conflicting affine reductions")
                new[k]=row
                break
        if rank["scaleless_free_loop"]:new[k]={}
        item={"target":list(k),"sector":cov.sector(k),"occurrences":count[k],"rank":rank,"matches":matches,"remainder":p.encode(new[k]) if k in new else None}
        records.append(item)
        print("VP05_202203_LOWER_IDENTITY",json.dumps(item),flush=True)
    final=apply(checks,new,candidates)
    remaining=joint.count_residuals(final,candidates)
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(final[0][i:i+32],final[1][i:i+32])) for i in (0,32)]
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_202203_LOWER_IDENTITY_NOT_RETENTION","records":records,"rules":[[list(k),p.encode(v)] for k,v in sorted(new.items())],"ready":ready,"remaining":[[list(k),n] for k,n in sorted(remaining.items())],"final_checks":final,"checkpoint_replayed":False,"checkpoint_hash_independently_pinned":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_202203_LOWER_IDENTITY_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"identities":len(new),"ready":ready,"residuals":len(remaining),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
