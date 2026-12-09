"""Targeted residual recovery: analytic rules then bounded neighboring IBPs."""
import json,time,collections
from examples import three_loop_stage5_vp05_lower_frontier_exact as prev
front=prev.front;pilot=prev.pilot;lower=prev.lower;m=prev.m;b=prev.b;p=prev.p;sp=prev.sp;cov=prev.cov;retry=prev.retry;exact=prev.exact
ROOT=prev.ROOT.parent/"vp05_stage5_lower_residual"
SOURCE=prev.ROOT/"report_1796799569107684500.json"
SHA="07604d7dffee401d654745871b6ffa80da0e6bea04990b792931023c802569ca"
def neighbors(keys,seen,sec):
    out=set()
    for k in keys:
        for i in range(12):
            for delta in (-1,1):
                x=list(k);x[i]+=delta;x=tuple(x);mask=cov.sector(x)
                if x not in seen and mask and mask&sec==mask and p.q.scope(x,8,6,2):out.add(x)
    return sorted(out)
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    report=b.v.load(SOURCE);pins.update(report["evidence"]);b.r.check_pins(pins)
    b.v.require(report["status"]=="VP05_STAGE5_LOWER_FRONTIER_EXACT_NOT_RETENTION","Report scope")
    prior=b.v.load(prev.SOURCE)
    b.v.require(pins.get(str(prev.SOURCE))==prev.SHA,"Frontier pin")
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

    b.v.require(len(rules)==110,"Rule inventory")

    b.v.require(len(rules)==110,"Old rules")
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    ROOT.mkdir(exist_ok=True)
    originals={};finals={};seen_by={};newrules={}
    for job in report["jobs"]:
        sec=job["sector"];path=pilot.ROOT/f"sec{sec}.json";saved=b.v.load(path)
        records=[];sources=[];seen=set()
        oldrules={tuple(x["target"]):lower.decode(x["remainder"]) for x in data["records"]}
        def ingest(path,recs,initial):
            for rec in recs:
                k=tuple(rec["seed"]);ij=tuple(rec["operator"]);raw=p.q.exact_row(k,kernel[ij],*ij)
                sub,_=pilot.substitute(raw,oldrules if initial else rules)
                b.v.require(p.encode(raw)==rec["raw"] and p.encode(sub)==rec["substituted"],"Old source replay")
                sources.append({"index":len(records),"source_file":path.name,"source_sha256":pins[str(path)],"seed":rec["seed"],"operator":rec["operator"]})
                records.append(raw);seen.add(k)
        ingest(path,saved["records"],True)
        for rr in next(j for j in prior["jobs"] if j["sector"]==sec)["rounds"]:
            path=front.ROOT/f"sec{sec}_round{rr['round']:02d}.json"
            b.v.require(pins.get(str(path))==rr["sha256"],"Round pin")
            final=b.v.load(path);ingest(path,final["records"],False)
        originals[sec]=records;finals[sec]=final;seen_by[sec]=seen
        targets=[tuple(x["target"]) for x in final["checks"][0]]
        def source(ref):
            i=ref["index"];b.v.require(type(i)==int and 0<=i<len(sources) and ref==sources[i],"Prior source")
            seed=tuple(ref["seed"]);ij=tuple(ref["operator"])
            return pilot.substitute(p.q.exact_row(seed,kernel[ij],*ij),rules)[0]
        for item in job["results"]:
            k=tuple(item["target"]);path=prev.ROOT/f"sec{sec}_target{targets.index(k):02d}.json"
            b.v.require(pins.get(str(path))==item["certificate_sha256"],"Certificate pin")
            cert=b.v.load(path)
            b.v.require(cert["target"]==list(k) and cert["remainder"]==item["remainder"] and cert["source_sha256"]==prev.SHA,"Certificate scope")
            expected=[(pt,front.align_targets(check,targets)[targets.index(k)]) for pt,check in zip(p.old.POINTS,final["checks"])]
            retry.m.Verifier(candidates,deadline).target_rule(cert,source,{},expected)
            lower.add(newrules,k,lower.decode(cert["remainder"]),candidates)
    b.v.require(len(newrules)==11 and not set(newrules)&set(rules),"New rule count")
    rules.update(newrules)
    residuals={tuple(x["integral"]) for j in report["jobs"] for item in j["unresolved"] for x in item["residuals"]}
    b.v.require(len(residuals)==9,"Residual scope")
    common=m.shell.common
    red=b.f.Reducer(props,196,deadline);b.v.require(red.map in b.v.load(b.a.PILOT)["maps"],"196 affine map")
    def factor(k):
        b.a.begin_seed(red);return {m.MASTER:sp.cancel(red.reduce(k))}
    analytic=[]
    for k in sorted(residuals):
        if cov.sector(k)==196:
            vals=factor(k);method="factorized196"
        elif cov.sector(k)==204:
            m.dot.verify_geometry(props)
            _,moms=m.r.m.cov.centered(props)
            polys=[m.r.m.cov.structure.r.polynomial(v,p0.mass) for v,p0 in zip(moms,props)]
            numerator=sp.expand(sp.prod(q**(-x) for q,x in zip(polys,k) if x<0))
            projected=m.r.internal_average(m.reflect_linear(m.r.global_average(numerator),k))
            terms=m.projected_terms(projected,k);vals={}
            J,D=m.dot.rules(3)
            for j,c in terms.items():
                if cov.sector(j)==204:
                    n=-j[4];s,nd=cov.degree(j)
                    b.v.require(s==n and 0<=n<=3 and nd in (0,1),"Radial scope")
                    rr=dict(zip((m.BASE,m.MASTER),(J if nd==0 else D)[n]))
                elif common.kind(j)=="factorized":
                    rd=b.f.Reducer(props,cov.sector(j),deadline)
                    ext=b.v.load(common.ROOT/"extension.json")
                    maps={x["sector"]:x["map"] for x in ext["results"]}
                    b.v.require(rd.map in b.v.load(b.a.PILOT)["maps"] if cov.sector(j) in b.f.SECTORS else rd.map==maps[cov.sector(j)],"Affine map")
                    b.a.begin_seed(rd);rr={m.MASTER:rd.reduce(j)}
                else:raise ValueError("Unsupported projection term "+str(j))
                for q,v in rr.items():vals[q]=vals.get(q,0)+c*v
            method="linear204"
        else:continue
        vals={j:sp.cancel(v) for j,v in vals.items() if sp.cancel(v)!=0}
        lower.add(rules,k,vals,candidates)
        analytic.append({"target":list(k),"remainder":p.encode(vals),"method":method})
    cov.save_report(ROOT/"analytic.json",{"source_sha256":SHA,"rules":analytic})
    print("VP05_RESIDUAL_ANALYTIC",json.dumps(analytic),flush=True)
    jobs=[]
    for job in report["jobs"]:
        sec=job["sector"];targets=[tuple(x["target"]) for x in job["unresolved"]]
        seen=seen_by[sec];raws=originals[sec];rows=[pilot.substitute(x,rules)[0] for x in raws]
        engines=[p.Echelon(pt[0],candidates,deadline) for pt in p.old.POINTS]
        for row in rows:
            for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(row,pt))
        rounds=[]
        for rid in range(5):
            checks=[front.evaluate(e,targets,rules,pt) for e,pt in zip(engines,p.old.POINTS)]
            remaining={tuple(k) for check in checks for item in check if not item["candidate_only"] for k,c in item["remainder"] if c and tuple(k) not in candidates}
            both=sum(all(x["candidate_only"] for x in pair) for pair in zip(*checks))
            stats={"sector":sec,"round":rid,"resolved":both,"targets":len(targets),"residuals":len(remaining),"rows":len(raws),"candidate_relations":[e.candidate_relations for e in engines]}
            cov.save_report(ROOT/f"sec{sec}_round{rid:02d}.json",{"stats":stats,"checks":checks,"source_sha256":SHA,"seeds":[list(k) for k in sorted(seen)],"raw_rows":[p.encode(x) for x in raws]})
            rounds.append(stats);print("VP05_RESIDUAL_ROUND",json.dumps(stats),flush=True)
            if not remaining or any(e.candidate_relations for e in engines) or rid==4:break
            ranked=[]
            for k in neighbors(remaining,seen,sec):
                if time.monotonic()>=deadline:raise TimeoutError("Neighbor deadline")
                rr=[p.q.exact_row(k,entries,*ij) for ij,entries in sorted(kernel.items())]
                score=sum(len(set(x)&remaining) for x in rr)
                if score:ranked.append((-score,k,rr))
            if not ranked:break
            for _,k,rr in sorted(ranked,key=lambda x:(x[0],x[1]))[:32]:
                seen.add(k)
                for raw in rr:
                    raws.append(raw);sub=pilot.substitute(raw,rules)[0]
                    for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(sub,pt))
        jobs.append({"sector":sec,"rounds":rounds})
    b.r.check_pins(pins)
    payload={"status":"VP05_STAGE5_LOWER_RESIDUAL_NOT_RETENTION","jobs":jobs,"analytic_rules":analytic,"prior_certificates_reverified":11,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"resolved":sum(j["rounds"][-1]["resolved"] for j in jobs),"targets":13,"analytic":len(analytic),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
