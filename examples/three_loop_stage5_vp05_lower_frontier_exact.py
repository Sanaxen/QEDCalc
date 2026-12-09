"""Exact DAG certificates for the eleven frontier successes and residual inventory."""
import json,time
from examples import three_loop_stage5_vp05_lower_frontier as front
from examples import three_loop_vp05_sec77_exact_retry as retry
pilot=front.pilot;lower=front.lower;m=front.m;b=front.b;p=front.p;sp=front.sp;cov=front.cov
exact=retry.exact
ROOT=front.ROOT.parent/"vp05_stage5_lower_frontier_exact"
SOURCE=front.ROOT/"summary.json"
SHA="086165f3aae359a1149c3903f80f45bd4efd7e12412289bf98ea7059dd3ce0fc"
def reasons(k,seen,sec,candidates,rules):
    mask=cov.sector(k);out=[]
    if k in seen:out.append("already_seeded")
    if k in candidates:out.append("candidate")
    if k in rules:out.append("known_rule")
    if not mask or mask&sec!=mask:out.append("outside_subsector")
    if not p.q.scope(k,8,6,2):out.append("outside_seed_scope")
    return out
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    prior=b.v.load(SOURCE);pins.update(prior["evidence"]);b.r.check_pins(pins)
    b.v.require(prior["status"]=="VP05_STAGE5_LOWER_FRONTIER_NOT_RETENTION" and prior["rules"]==110,"Frontier scope")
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
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    ROOT.mkdir(exist_ok=True);jobs=[]
    for job in prior["jobs"]:
        sec=job["sector"];path=pilot.ROOT/f"sec{sec}.json"
        b.v.require(str(path) in pins,"Pilot pin")
        saved=b.v.load(path);oldrules={tuple(x["target"]):lower.decode(x["remainder"]) for x in data["records"]}
        records=[];sources=[];rows=[];seen=set();pairs=set()
        def regenerate(rec,initial):
            k=tuple(rec["seed"]);ij=tuple(rec["operator"])
            raw=p.q.exact_row(k,kernel[ij],*ij)
            sub,_=pilot.substitute(raw,oldrules if initial else rules)
            b.v.require(p.encode(raw)==rec["raw"] and p.encode(sub)==rec["substituted"],"Source row mismatch")
            return pilot.substitute(raw,rules)[0]
        def ingest(path,recs,initial):
            for rec in recs:
                k=tuple(rec["seed"]);ij=tuple(rec["operator"])
                b.v.require((k,ij) not in pairs,"Duplicate row")
                pairs.add((k,ij));seen.add(k)
                sources.append({"index":len(records),"source_file":path.name,"source_sha256":pins[str(path)],"seed":rec["seed"],"operator":rec["operator"]})
                records.append((rec,initial));rows.append(regenerate(rec,initial))
        ingest(path,saved["records"],True)
        for rr in job["rounds"]:
            path=front.ROOT/f"sec{sec}_round{rr['round']:02d}.json"
            pins[str(path)]=rr["sha256"];b.r.check_pins({str(path):rr["sha256"]})
            final=b.v.load(path)
            b.v.require(final["stats"]=={k:v for k,v in rr.items() if k!="sha256"} and final["source_sha256"]==front.SHA,"Round scope")
            ingest(path,final["records"],False)
        b.v.require(len(rows)==job["rounds"][-1]["rows"] and len(rows)==15*len(seen),"Row scope")
        targets=[tuple(x["target"]) for x in final["checks"][0]]
        expected=[front.align_targets(c,targets) for c in final["checks"]]
        engines=[retry.make_trace(rows,candidates,pt,deadline) for pt in p.old.POINTS]
        b.v.require(all(front.evaluate(e,targets,rules,pt)==check for e,pt,check in zip(engines,p.old.POINTS,expected)),"Modular replay")
        ready=[k for k,items in zip(targets,zip(*expected)) if k not in rules and all(x["candidate_only"] for x in items)]
        unresolved=[]
        for k,items in zip(targets,zip(*expected)):
            if all(x["candidate_only"] for x in items):continue
            keys={tuple(j) for item in items for j,c in item["remainder"] if c and tuple(j) not in candidates}
            info=[{"integral":list(j),"sector":cov.sector(j),"degree":list(cov.degree(j)),"exclusions":reasons(j,seen,sec,candidates,rules)} for j in sorted(keys)]
            b.v.require(all(x["exclusions"] for x in info),"Unexpected eligible residual")
            unresolved.append({"target":list(k),"residuals":info})
        b.v.require((len(ready),len(unresolved))=={204:(5,3),228:(6,10)}[sec],"Target counts")
        cov.save_report(ROOT/f"sec{sec}_residuals.json",{"sector":sec,"unresolved":unresolved,"source_sha256":SHA})
        print("VP05_FRONTIER_RESIDUALS",json.dumps({"sector":sec,"unresolved":len(unresolved),"unique_residual_keys":len({tuple(x["integral"]) for item in unresolved for x in item["residuals"]})}),flush=True)
        def source(ref):
            i=ref["index"]
            b.v.require(type(i)==int and 0<=i<len(sources) and ref==sources[i],"Source reference")
            return regenerate(*records[i])
        def expect(k):return [(pt,check[targets.index(k)]) for pt,check in zip(p.old.POINTS,expected)]
        def verify(cert,k):
            b.v.require(cert["source_sha256"]==SHA and cert["sector"]==sec and cert["target"]==list(k),"Certificate scope")
            verifier=retry.m.Verifier(candidates,deadline)
            verifier.target_rule(cert,source,{},expect(k))
        pending=set(ready);results=[];failures=[]
        def register(path,k):
            cert=b.v.load(path);verify(cert,k);digest=b.v.digest(path);pins[str(path)]=digest
            results.append({"target":list(k),"remainder":cert["remainder"],"pivots":len(cert["pivots"]),"certificate_sha256":digest,"exact_identity_verified":True})
            pending.remove(k);print("VP05_FRONTIER_EXACT_VERIFIED",json.dumps({"sector":sec,**results[-1]}),flush=True)
        def dest(k):return ROOT/f"sec{sec}_target{targets.index(k):02d}.json"
        for k in sorted(pending):
            if dest(k).exists():register(dest(k),k)
        for pt in (*p.old.POINTS,*retry.POINTS):
            if not pending:break
            try:eng=retry.make_trace(rows,candidates,pt,deadline)
            except (ValueError,ZeroDivisionError):continue
            builder=exact.Exact(rows,eng,pt,deadline);traces=[]
            for k in sorted(pending):
                free,direct=eng.target_trace(k)
                if set(free)<=candidates:traces.append((k,direct,exact.dependency_order(eng.trace,direct)))
            for k,direct,deps in sorted(traces,key=lambda x:(len(x[2]),x[0])):
                try:
                    cert,result=retry.make_certificate(builder,sources,k,direct,deps,{},[],pt)
                    if not set(result)<=candidates or any([[list(j),v] for j,v in sorted(builder.evalrow(result,q).items())]!=item["remainder"] for q,item in expect(k)):
                        raise ValueError("Exact remainder mismatch")
                except (ValueError,ZeroDivisionError) as exc:
                    failures.append({"target":list(k),"point":list(pt),"reason":str(exc)});continue
                except RuntimeError as exc:
                    if str(exc) not in retry.PATH_ERRORS:raise
                    failures.append({"target":list(k),"point":list(pt),"reason":str(exc)});continue
                cert["source_sha256"]=SHA;cert["sector"]=sec;cert.pop("retry_source_sha256")
                verify(cert,k);cov.save_report(dest(k),cert);register(dest(k),k)
        jobs.append({"sector":sec,"results":sorted(results,key=lambda x:x["target"]),"deferred":[list(k) for k in sorted(pending)],"failures":failures,"unresolved":unresolved})
    b.r.check_pins(pins)
    payload={"status":"VP05_STAGE5_LOWER_FRONTIER_EXACT_NOT_RETENTION","jobs":jobs,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    report_path=ROOT/f"report_{time.time_ns()}.json"
    cov.save_report(report_path,payload)
    print("VP05_FRONTIER_EXACT_REPORT",str(report_path),flush=True)
    print(payload["status"],json.dumps({"verified":sum(len(j["results"]) for j in jobs),"deferred":sum(len(j["deferred"]) for j in jobs),"unresolved":sum(len(j["unresolved"]) for j in jobs),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
