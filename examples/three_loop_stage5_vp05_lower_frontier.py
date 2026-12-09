"""Adaptive bounded frontier, preserving all unresolved columns and provenance."""
import json,time,collections
from examples import three_loop_stage5_vp05_lower_boundary_pilot as pilot
m=pilot.m;b=pilot.b;p=pilot.p;sp=pilot.sp;cov=pilot.cov;lower=pilot.lower
ROOT=pilot.ROOT.parent/"vp05_stage5_lower_frontier"
SOURCE=pilot.ROOT/"summary.json"
SHA="6c52700ee0180f4c4c150d2285a06c3aba50a830923ba3c0128cfd24ed10db72"
SECTORS=(204,228)
ROUNDS=8
BATCH=32
def choose(checks,seen,sec,candidates,rules):
    counts=collections.Counter()
    for check in checks:
        for item in check:
            if item["candidate_only"]:continue
            for key,c in item["remainder"]:
                k=tuple(key);mask=cov.sector(k)
                if c and k not in seen and k not in candidates and k not in rules and mask and mask&sec==mask and p.q.scope(k,8,6,2):
                    counts[k]+=1
    return sorted(counts,key=lambda k:(-counts[k],sum(abs(x) for x in k),k))[:BATCH]
def align_targets(items,targets):
    by_key={tuple(x["target"]):x for x in items}
    if len(by_key)!=len(items) or len(set(targets))!=len(targets) or set(by_key)!=set(targets):
        raise ValueError("Target membership or duplicate")
    return [by_key[k] for k in targets]
def evaluate(engine,targets,rules,point):
    out=[]
    for key in targets:
        free={}
        for j,v in p.field_row(rules.get(key,{key:sp.S.One}),point).items():
            for k,c in engine.target(j)["remainder"]:
                k=tuple(k);free[k]=(free.get(k,0)+v*c)%point[0]
        free={k:v for k,v in free.items() if v}
        out.append({"target":list(key),"candidate_only":set(free)<=engine.candidates,"remainder":[[list(k),v] for k,v in sorted(free.items())]})
    return out
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    prior=b.v.load(SOURCE);pins.update(prior["evidence"]);b.r.check_pins(pins)
    b.v.require(prior["status"]=="VP05_STAGE5_LOWER_BOUNDARY_PILOT_NOT_RETENTION" and sum(x["rows"] for x in prior["jobs"])==1335,"Pilot scope")
    b.v.require(pins.get(str(pilot.SOURCE))==pilot.SHA,"Rule pin")
    data=b.v.load(pilot.SOURCE)
    b.v.require(pins.get(str(lower.SOURCE))==lower.SHA,"Boundary pin")
    boundary=b.v.load(lower.SOURCE)
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidates")
    rules={}
    for item in data["records"]:
        b.v.require(pins.get(item["source"])==item["source_sha256"],"Rule provenance")
        lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(len(rules)==75,"Rules")
    # Add the already certified pure/mixed/single-dot analytic rules and
    # inverse radial lower-sector rules, not newly guessed substitutions.
    dot=m.dot
    for root in (dot.ROOT,dot.r.ROOT,dot.s.ROOT):
        path=root/"summary.json"
        b.v.require(str(path) in pins,"Analytic pin")
        for item in b.v.load(path)["results"]:
            lower.add(rules,item["integral"],{j:v for j,v in zip((m.BASE,m.MASTER),map(sp.sympify,item["coefficients"])) if v!=0},candidates)
    for n,vals in enumerate(dot.scalar.coefficients(6)):
        k=list(m.BASE);k[4]=-n
        lower.add(rules,k,{j:v for j,v in zip((m.BASE,m.MASTER),vals) if v!=0},candidates)
    ip=lower.review.SOURCE
    b.v.require(pins.get(str(ip))==lower.review.SHA,"Inverse pin")
    for item in b.v.load(ip)["inverse_rules"]:
        lower.add(rules,item["integral"],lower.decode(item["remainder"]),candidates)
    # Normalize zero coefficients before comparison/substitution.
    rules={k:{j:sp.cancel(v) for j,v in row.items() if v!=0} for k,row in rules.items()}
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    ROOT.mkdir(exist_ok=True);jobs=[]
    for sec in SECTORS:
        path=pilot.ROOT/f"sec{sec}.json";digest=b.v.digest(path);saved=b.v.load(path)
        b.v.require(saved["summary"]==next(x for x in prior["jobs"] if x["sector"]==sec) and saved["source_sha256"]==pilot.SHA,"Pilot sector scope")
        pins[str(path)]=digest
        targets=[tuple(x["target"]) for x in saved["checks"][0]["substituted"]["targets"]]
        b.v.require(len(targets)==len(set(targets))==32 and not set(targets)&candidates,"Target scope")
        oldrules={tuple(x["target"]):lower.decode(x["remainder"]) for x in data["records"]}
        initial=[];seen=set();keys=set()
        for rec in saved["records"]:
            k=tuple(rec["seed"]);ij=tuple(rec["operator"])
            b.v.require((k,ij) not in keys,"Duplicate row")
            keys.add((k,ij));seen.add(k)
            raw=p.q.exact_row(k,kernel[ij],*ij)
            sub,_=pilot.substitute(raw,oldrules)
            b.v.require(p.encode(raw)==rec["raw"] and p.encode(sub)==rec["substituted"],"Regenerated pilot row")
            initial.append(raw)
        b.v.require(seen==set(pilot.schedule(sec,{k for k in candidates if cov.sector(k)==sec})) and len(keys)==15*len(seen),"Seed coverage")
        baseline=[]
        for check,point in zip(saved["checks"],p.old.POINTS):
            b.v.require(check["point"]==list(point),"Point scope")
            a=align_targets(check["augmented"]["targets"],targets)
            s=align_targets(check["substituted"]["targets"],targets)
            matches=sum(x["remainder"]==y["remainder"] for x,y in zip(a,s))
            baseline.append({"point":list(point),"remainder_matches":matches,"candidate_only_matches":sum(x["candidate_only"]==y["candidate_only"] for x,y in zip(a,s))})
        engines=[p.Echelon(pt[0],candidates,deadline) for pt in p.old.POINTS]
        def insert(raw):
            sub,_=pilot.substitute(raw,rules)
            for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(sub,pt))
            return sub
        for raw in initial:insert(raw)
        rounds=[];schedule=[];row_count=len(initial)
        for r in range(ROUNDS+1):
            records=[]
            for k in schedule:
                if time.monotonic()>=deadline:raise TimeoutError("Frontier deadline")
                b.v.require(k not in seen,"Duplicate adaptive seed")
                seen.add(k)
                for ij,entries in sorted(kernel.items()):
                    raw=p.q.exact_row(k,entries,*ij);sub=insert(raw);row_count+=1
                    records.append({"seed":list(k),"operator":list(ij),"raw":p.encode(raw),"substituted":p.encode(sub)})
            checks=[evaluate(e,targets,rules,pt) for e,pt in zip(engines,p.old.POINTS)]
            both=sum(all(x["candidate_only"] for x in items) for items in zip(*checks))
            nxt=choose(checks,seen,sec,candidates,rules) if both<32 else []
            stats={"sector":sec,"round":r,"seeds":len(seen),"rows":row_count,"both_points_candidate_only":both,"direct_known_targets":sum(k in rules for k in targets),"new_candidate_only":sum(k not in rules and all(x["candidate_only"] for x in items) for k,items in zip(targets,zip(*checks))),"candidate_relations":[e.candidate_relations for e in engines],"pivot_rank":[len(e.piv) for e in engines],"next_seeds":len(nxt)}
            dest=ROOT/f"sec{sec}_round{r:02d}.json"
            cov.save_report(dest,{"stats":stats,"schedule":[list(k) for k in schedule],"records":records,"checks":checks,"next_schedule":[list(k) for k in nxt],"source_sha256":SHA,"full_closure_proven":False})
            rounds.append({**stats,"sha256":b.v.digest(dest)})
            print("VP05_LOWER_FRONTIER_ROUND",json.dumps(stats),flush=True)
            if not nxt or any(e.candidate_relations for e in engines):break
            schedule=nxt
        jobs.append({"sector":sec,"baseline_comparison":baseline,"rounds":rounds})
    b.r.check_pins(pins)
    payload={"status":"VP05_STAGE5_LOWER_FRONTIER_NOT_RETENTION","jobs":jobs,"rules":len(rules),"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"jobs":len(jobs),"candidate_only":sum(j["rounds"][-1]["both_points_candidate_only"] for j in jobs),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
