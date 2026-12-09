"""Replay pinned 202/203 rows jointly with analytic lower-sector elimination."""
import collections,functools,json,time
from pathlib import Path
from examples import three_loop_stage5_vp05_202203_frontier as prior
m=prior.m;b=prior.b;p=prior.p;sp=prior.sp;cov=prior.cov;front=prior.front;pilot=prior.pilot;lower=prior.lower;last=prior.last;inv=prior.inv
ROOT=prior.ROOT.parent/"vp05_stage5_202203_joint"
SOURCE=prior.ROOT/"summary.json"
SHA="c3306e05eb835ed1b03066d4bad04b6155dc943a4d91a3c03bed2bce6d1d1c6d"
def classify(matrix,masses,sec):
    active=[i for i in range(12) if sec&(1<<i)]
    rank=matrix[active,:].rank() if active else 0
    if rank<3:return "zero"
    if len(active)==3:return "zero" if any(masses[i]=="0" for i in active) else "factorized"
    return "other"
def count_residuals(checks,candidates):
    return last.residual_count(checks,candidates)
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    b.v.require(data["status"]=="VP05_STAGE5_202203_FRONTIER_NOT_RETENTION" and data["rules"]==135,"Prior scope")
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
    momenta=[b.f.a.momentum(x) for x in props];matrix=sp.Matrix([[v.coeff(x) for x in m.old.MOM[:3]] for v in momenta])
    masses=[x.mass for x in props]
    geometry={sec:classify(matrix,masses,sec) for sec in range(204) if sec&203==sec}
    reducers={};dynamic={}
    @functools.lru_cache(maxsize=8192)
    def reduce(k):
        if k in rules:return rules[k]
        if k in candidates:return {k:sp.S.One}
        sec=cov.sector(k);tag=geometry.get(sec,"other")
        if tag=="zero":out={}
        elif tag=="factorized" and sum(-x for x in k if x<0)<=b.f.MAX_DEGREE and sum(max(x-1,0) for x in k)<=b.f.MAX_DOTS:
            if sec not in reducers:
                # Actual rank is necessary but not sufficient for unit-Jacobian factorization.
                active=[i for i in range(12) if sec&(1<<i)]
                if abs(matrix[active,:].det())!=1:return {k:sp.S.One}
                reducers[sec]=b.f.Reducer(props,sec,deadline)
                b.v.require(reducers[sec].reduce(b.f.scalar(sec))==1,"Factorized scalar normalization")
            rd=reducers[sec];b.a.begin_seed(rd);v=sp.cancel(rd.reduce(k));out={m.MASTER:v} if v else {}
        else:return {k:sp.S.One}
        dynamic[k]=out;return out
    def substitute(raw):
        out={}
        for k,c in raw.items():
            for j,v in reduce(k).items():out[j]=out.get(j,0)+c*v
        return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0}
    ROOT.mkdir(exist_ok=True)
    engines=[p.Echelon(pt[0],candidates,deadline) for pt in p.old.POINTS]
    seen=set();sources=[]
    def add(k,ij):
        if (k,ij) in seen:return
        if time.monotonic()>=deadline:raise TimeoutError("Joint budget")
        seen.add((k,ij));row=substitute(p.q.exact_row(k,kernel[ij],*ij))
        sources.append({"index":len(sources),"seed":list(k),"operator":list(ij)})
        for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(row,pt))
    targets=[tuple(k) for j in data["jobs"] for k in j["diagnostic_targets"]]
    b.v.require(len(set(targets))==64,"Target scope")
    def checks():
        # Apply exact dynamic identities to original target as well.
        return [front.evaluate(e,targets,{**rules,**dynamic},pt) for e,pt in zip(engines,p.old.POINTS)]
    def record(rid):
        ch=checks();count=count_residuals(ch,candidates)
        stats={"round":rid,"rows":len(sources),"ready":[sum(all(x["candidate_only"] for x in pair) for pair in zip(ch[0][i:i+32],ch[1][i:i+32])) for i in (0,32)],"residual_sectors":{str(k):v for k,v in sorted(collections.Counter(cov.sector(k) for k in count).items())},"candidate_relations":[e.candidate_relations for e in engines],"dynamic_rules":len(dynamic)}
        path=ROOT/f"round{rid:02d}.json"
        cov.save_report(path,{"source_sha256":SHA,"stats":stats,"sources":sources,"checks":ch,"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())]})
        pins[str(path)]=b.v.digest(path)
        print("VP05_202203_JOINT_ROUND",json.dumps(stats),flush=True)
        return ch,count,{**stats,"sha256":pins[str(path)]}
    # Use pinned final sources from both systems, preserving exact seed/operator provenance.
    for job in data["jobs"]:
        sec=job["sector"];rr=job["rounds"][-1];path=prior.ROOT/f"sec{sec}_round{rr['round']:02d}.json"
        b.v.require(pins.get(str(path))==rr["sha256"],"Final source pin")
        saved=b.v.load(path);b.v.require(saved["checks"]==job["final_checks"] and len(saved["sources"])==rr["rows"],"Final source scope")
        for i,ref in enumerate(saved["sources"]):
            k=tuple(ref["seed"]);ij=tuple(ref["operator"])
            b.v.require(ref["index"]==i and cov.sector(k)&sec==cov.sector(k) and p.q.scope(k,8,6,2),"Source envelope")
            add(k,ij)
    rounds=[]
    for rid in range(5):
        ch,count,stats=record(rid);rounds.append(stats)
        if not count or any(e.candidate_relations for e in engines) or rid==4:break
        # Solve lower sectors first; add actual residual seeds before inverse neighbors.
        low=min(k.bit_count() for k in map(cov.sector,count))
        selected=[]
        for k in sorted(count,key=lambda k:(cov.sector(k).bit_count(),-count[k],sum(abs(x) for x in k),k)):
            if cov.sector(k).bit_count()!=low:continue
            if p.q.scope(k,8,6,2) and any((k,ij) not in seen for ij in kernel):selected.append(k)
            if len(selected)>=24:break
        if not selected:
            seeded={k for k,ij in seen}
            ranked=[]
            for k,ij in last.proposals(count,seeded,203,kernel):
                if time.monotonic()>=deadline:raise TimeoutError("Joint probe budget")
                row=substitute(p.q.exact_row(k,kernel[ij],*ij))
                normals=[inv.normal(p.field_row(row,pt),e) for pt,e in zip(p.old.POINTS,engines)]
                hits=[set(x)&set(count) for x in normals]
                if all(hits):ranked.append((cov.sector(k).bit_count(),-sum(sum(count[j] for j in h) for h in hits),k))
            for _,__,k in sorted(ranked):
                if k not in selected:selected.append(k)
                if len(selected)>=24:break
        if not selected:break
        for k in selected:
            for ij in sorted(kernel):add(k,ij)
    b.r.check_pins(pins)
    # JSON keys must be strings for immutable rerun comparison.
    payload={"status":"VP05_STAGE5_202203_JOINT_NOT_RETENTION","rounds":rounds,"geometry":{str(k):v for k,v in geometry.items()},"final_checks":ch,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_202203_JOINT_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"ready":rounds[-1]["ready"],"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
