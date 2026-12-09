"""Replay residual rounds, certify ready targets, and use inverse kernel probes."""
import json,time,collections
from examples import three_loop_stage5_vp05_lower_residual as res
from examples import three_loop_vp05_parent_inverse as inv
prev=res.prev;front=res.front;pilot=res.pilot;lower=res.lower;m=res.m;b=res.b;p=res.p;sp=res.sp;cov=res.cov;retry=res.retry;exact=res.exact
ROOT=res.ROOT.parent/"vp05_stage5_lower_residual_exact"
SOURCE=res.ROOT/"summary.json"
SHA="6c74c4ca94c91f2303ddbcd63dbbdb37c40ae9287abcd13c4dfe90587a7154c3"
def residual_count(checks,candidates):
    return collections.Counter(tuple(k) for check in checks for item in check for k,c in item["remainder"] if c and tuple(k) not in candidates)
def proposals(count,seen,sec,kernel):
    scores=collections.Counter()
    for k,n in count.items():
        for seed,ops in inv.inverse_seeds(k,kernel).items():
            mask=cov.sector(seed)
            if seed not in seen and mask and mask&sec==mask and p.q.scope(seed,8,6,2):
                for ij in ops:scores[seed,ij]+=n
    return sorted(scores,key=lambda x:(-scores[x],sum(abs(k) for k in x[0]),x))[:192]
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    summary=b.v.load(SOURCE);pins.update(summary["evidence"]);b.r.check_pins(pins)
    b.v.require(summary["status"]=="VP05_STAGE5_LOWER_RESIDUAL_NOT_RETENTION","Residual summary")
    report=b.v.load(res.SOURCE);b.v.require(pins.get(str(res.SOURCE))==res.SHA,"Prior report pin")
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

    b.v.require(analytic==summary["analytic_rules"] and len(rules)==124,"Analytic replay")
    jobs=[]
    for job in report["jobs"]:
        sec=job["sector"];targets=[tuple(x["target"]) for x in job["unresolved"]]
        seen=set(seen_by[sec]);raws=list(originals[sec])
        # Reconstruct original source provenance, then replay the deterministic
        # neighbor schedule exactly; no trust in unpinned round raw rows.
        refs=[]
        path=pilot.ROOT/f"sec{sec}.json"
        for rec in b.v.load(path)["records"]:refs.append((tuple(rec["seed"]),tuple(rec["operator"])))
        for rr in next(j for j in prior["jobs"] if j["sector"]==sec)["rounds"]:
            path=front.ROOT/f"sec{sec}_round{rr['round']:02d}.json"
            for rec in b.v.load(path)["records"]:refs.append((tuple(rec["seed"]),tuple(rec["operator"])))
        engines=[exact.Trace(pt[0],candidates,deadline) for pt in p.old.POINTS];rows=[]
        def insert(raw):
            sub=pilot.substitute(raw,rules)[0];i=len(rows);rows.append(sub)
            for e,pt in zip(engines,p.old.POINTS):e.insert_source(p.field_row(sub,pt),i)
        for raw in raws:insert(raw)
        for rr in next(j for j in summary["jobs"] if j["sector"]==sec)["rounds"]:
            rid=rr["round"];path=res.ROOT/f"sec{sec}_round{rid:02d}.json";saved=b.v.load(path)
            if rid:
                ranked=[]
                for k in res.neighbors(set(count),seen,sec):
                    if time.monotonic()>=deadline:raise TimeoutError("Replay deadline")
                    rs=[p.q.exact_row(k,entries,*ij) for ij,entries in sorted(kernel.items())]
                    score=sum(len(set(x)&set(count)) for x in rs)
                    if score:ranked.append((-score,k,rs))
                for _,k,rs in sorted(ranked,key=lambda x:(x[0],x[1]))[:32]:
                    seen.add(k)
                    for ij,raw in zip(sorted(kernel),rs):refs.append((k,ij));raws.append(raw);insert(raw)
            checks=[front.evaluate(e,targets,rules,pt) for e,pt in zip(engines,p.old.POINTS)]
            count=residual_count(checks,candidates)
            b.v.require(saved["stats"]==rr and saved["source_sha256"]==res.SHA and saved["checks"]==checks and saved["seeds"]==[list(k) for k in sorted(seen)] and saved["raw_rows"]==[p.encode(x) for x in raws],"Prior residual round replay")
            pins[str(path)]=b.v.digest(path)
        b.v.require(len(refs)==len(rows)==len(raws) and len(set(refs))==len(refs),"Source inventory")
        initial_ready={k for k,items in zip(targets,zip(*checks)) if all(x["candidate_only"] for x in items)}
        initial_residuals=[[list(k),n] for k,n in sorted(count.items())]
        print("VP05_RESIDUAL_EXACT_BASELINE",json.dumps({"sector":sec,"ready":len(initial_ready),"residuals":initial_residuals}),flush=True)
        rounds=[]
        for rid in range(6):
            if not count or any(e.candidate_relations for e in engines):break
            ranked=[]
            for seed,ij in proposals(count,seen,sec,kernel):
                if time.monotonic()>=deadline:raise TimeoutError("Inverse probe deadline")
                raw=p.q.exact_row(seed,kernel[ij],*ij);sub=pilot.substitute(raw,rules)[0]
                normals=[inv.normal(p.field_row(sub,pt),e) for pt,e in zip(p.old.POINTS,engines)]
                hits=[set(x)&set(count) for x in normals]
                if not all(hits):continue
                leads=[max((k for k in x if k not in candidates),key=b.f.e.b.c.key,default=None) for x in normals]
                score=(sum(k in count for k in leads),sum(sum(count[k] for k in h) for h in hits),-sum(len(set(x)-set(count)-candidates) for x in normals))
                ranked.append((tuple(-x for x in score),seed,ij))
            selection=[]
            for _,k,ij in sorted(ranked):
                if k not in selection:selection.append(k)
                if len(selection)==24:break
            if not selection:break
            for k in selection:
                seen.add(k)
                for ij,entries in sorted(kernel.items()):
                    raw=p.q.exact_row(k,entries,*ij);refs.append((k,ij));raws.append(raw);insert(raw)
            checks=[front.evaluate(e,targets,rules,pt) for e,pt in zip(engines,p.old.POINTS)]
            count=residual_count(checks,candidates)
            stats={"sector":sec,"round":rid,"selected":len(selection),"rows":len(rows),"ready":sum(all(x["candidate_only"] for x in t) for t in zip(*checks)),"residuals":len(count),"candidate_relations":[e.candidate_relations for e in engines]}
            path=ROOT/f"sec{sec}_round{rid:02d}.json"
            cov.save_report(path,{"stats":stats,"selection":[list(k) for k in selection],"checks":checks,"source_sha256":SHA})
            rounds.append({**stats,"sha256":b.v.digest(path)})
            print("VP05_RESIDUAL_INVERSE_ROUND",json.dumps(stats),flush=True)
        # Verify ready targets even when their exact reduction starts from a
        # known analytic rule: explicit rule equations make target DAG uniform.
        ready={k for k,items in zip(targets,zip(*checks)) if all(x["candidate_only"] for x in items)}
        b.v.require(initial_ready<=ready,"Previously ready target lost")
        source_rows=list(rows);sources=[{"index":i,"seed":list(k),"operator":list(ij)} for i,(k,ij) in enumerate(refs)]
        for k,row in sorted(rules.items()):
            if k in candidates:continue
            eq={k:sp.S.One}
            for j,v in row.items():eq[j]=eq.get(j,0)-v
            sources.append({"index":len(source_rows),"rule":list(k)});source_rows.append(eq)
        def source(ref):
            i=ref["index"];b.v.require(type(i)==int and 0<=i<len(sources) and ref==sources[i],"Source identity")
            if "rule" in ref:
                k=tuple(ref["rule"]);out={k:sp.S.One}
                for j,v in rules[k].items():out[j]=out.get(j,0)-v
                return out
            k,ij=refs[i];return pilot.substitute(p.q.exact_row(k,kernel[ij],*ij),rules)[0]
        def expect(k):return [(pt,check[targets.index(k)]) for pt,check in zip(p.old.POINTS,checks)]
        def verify(cert,k):
            b.v.require(cert["source_sha256"]==SHA and cert["sector"]==sec and cert["target"]==list(k),"Certificate scope")
            retry.m.Verifier(candidates,deadline).target_rule(cert,source,{},expect(k))
        pending=set(ready);results=[];failures=[]
        def dest(k):return ROOT/f"sec{sec}_target{targets.index(k):02d}.json"
        def register(k):
            path=dest(k);cert=b.v.load(path);verify(cert,k);pins[str(path)]=b.v.digest(path);pending.remove(k)
            item={"target":list(k),"remainder":cert["remainder"],"pivots":len(cert["pivots"]),"certificate_sha256":pins[str(path)],"exact_identity_verified":True}
            results.append(item);print("VP05_RESIDUAL_EXACT_VERIFIED",json.dumps({"sector":sec,**item}),flush=True)
        for k in sorted(pending):
            if dest(k).exists():register(k)
        for pt in (*p.old.POINTS,*retry.POINTS):
            if not pending:break
            try:eng=retry.make_trace(source_rows,candidates,pt,deadline)
            except (ValueError,ZeroDivisionError):continue
            builder=exact.Exact(source_rows,eng,pt,deadline);traces=[]
            for k in sorted(pending):
                free,direct=eng.target_trace(k)
                if set(free)<=candidates:traces.append((k,direct,exact.dependency_order(eng.trace,direct)))
            for k,direct,deps in sorted(traces,key=lambda x:(len(x[2]),x[0])):
                try:
                    cert,result=retry.make_certificate(builder,sources,k,direct,deps,{},[],pt)
                    if not set(result)<=candidates or any([[list(j),v] for j,v in sorted(builder.evalrow(result,q).items())]!=item["remainder"] for q,item in expect(k)):raise ValueError("Exact remainder mismatch")
                except (ValueError,ZeroDivisionError) as exc:
                    failures.append({"target":list(k),"point":list(pt),"reason":str(exc)});continue
                except RuntimeError as exc:
                    if str(exc) not in retry.PATH_ERRORS:raise
                    failures.append({"target":list(k),"point":list(pt),"reason":str(exc)});continue
                cert["source_sha256"]=SHA;cert["sector"]=sec;cert.pop("retry_source_sha256")
                verify(cert,k);cov.save_report(dest(k),cert);register(k)
        jobs.append({"sector":sec,"initial_ready":len(initial_ready),"initial_residuals":initial_residuals,"rounds":rounds,"results":sorted(results,key=lambda x:x["target"]),"deferred":[list(k) for k in sorted(pending)],"failures":failures,"unresolved":[list(k) for k in targets if k not in ready],"final_checks":checks})
    b.r.check_pins(pins)
    payload={"status":"VP05_STAGE5_LOWER_RESIDUAL_EXACT_NOT_RETENTION","jobs":jobs,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_RESIDUAL_EXACT_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"verified":sum(len(j["results"]) for j in jobs),"deferred":sum(len(j["deferred"]) for j in jobs),"unresolved":sum(len(j["unresolved"]) for j in jobs),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
