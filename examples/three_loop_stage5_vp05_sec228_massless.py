"""Targeted scalar massless-line recurrence via exact original IBP identities."""
import itertools,json,time,functools
from pathlib import Path
from examples import three_loop_stage5_vp05_lower_residual_exact as last
res=last.res;prev=last.prev;front=last.front;pilot=last.pilot;lower=last.lower;m=last.m;b=last.b;p=last.p;sp=last.sp;cov=last.cov;retry=last.retry;exact=last.exact
ROOT=last.ROOT.parent/"vp05_stage5_sec228_massless"
SOURCE=last.ROOT/"report_1796801211553323900.json"
SHA="8e4869d7b012e5530d12431b1da21ac811b83c39eb985e9e88c7a11769aea5cd"
TARGET=(0,0,1,0,0,3,1,1,0,0,0,0)
LINES=(2,5,6,7)
BASE=tuple(int(i in LINES) for i in range(12))
def seeds(smax,dmax):
    out=set()
    for dots in range(dmax+1):
        for pos in itertools.combinations_with_replacement(LINES,dots):
            for n in range(smax+1):
                for neg in itertools.combinations_with_replacement(tuple(i for i in range(12) if i not in LINES),n):
                    k=list(BASE)
                    for i in pos:k[i]+=1
                    for i in neg:k[i]-=1
                    out.add(tuple(k))
    return sorted(out,key=lambda k:(sum(-x for x in k if x<0),sum(max(x-1,0) for x in k),-k[5],k))
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    latest=b.v.load(SOURCE);pins.update(latest["evidence"]);b.r.check_pins(pins)
    b.v.require(latest["status"]=="VP05_STAGE5_LOWER_RESIDUAL_EXACT_NOT_RETENTION" and sum(len(j["results"]) for j in latest["jobs"])==12 and [k for j in latest["jobs"] for k in j["unresolved"]]==[list(TARGET)],"Last residual scope")
    for j in latest["jobs"]:
        b.v.require(not j["deferred"],"Deferred proof")
    b.v.require(pins.get(str(last.SOURCE))==last.SHA and pins.get(str(res.SOURCE))==res.SHA,"Inherited reports")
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
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN and len(kernel)==15,"Kernel")
    ROOT.mkdir(exist_ok=True)
    def reuse(report,root):
        count=0
        for j in report["jobs"]:
            for item in j["results"]:
                matches=[Path(k) for k,h in pins.items() if Path(k).parent==root and h==item["certificate_sha256"]]
                b.v.require(len(matches)==1 and item["exact_identity_verified"] is True,"Prior certificate pin")
                cert=b.v.load(matches[0])
                b.v.require(cert["target"]==item["target"] and cert["remainder"]==item["remainder"] and cert["sector"]==j["sector"],"Prior certificate scope")
                lower.add(rules,cert["target"],lower.decode(cert["remainder"]),candidates);count+=1
        return count
    b.v.require(reuse(b.v.load(res.SOURCE),prev.ROOT)==11 and len(rules)==121,"First certificate group")
    for item in b.v.load(last.SOURCE)["analytic_rules"]:
        lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(len(rules)==124,"Analytic group")
    b.v.require(reuse(latest,last.ROOT)==12 and len(rules)==134 and TARGET not in rules,"Final rule group")
    # Every proper subsector is either factorized into three massive
    # tadpoles, or has a free/scaleless loop. Verify via actual loop ranks.
    momenta=[b.f.a.momentum(x) for x in props]
    matrix=sp.Matrix([[v.coeff(x) for x in m.old.MOM[:3]] for v in momenta])
    b.v.require([props[i].mass for i in LINES]==["m2","0","m2","m2"],"Massless line geometry")
    red=b.f.Reducer(props,196,deadline)
    b.v.require(red.map in b.v.load(b.a.PILOT)["maps"],"196 map")
    zero=set();geometry=[]
    for sec in range(229):
        if sec==228 or sec&228!=sec:continue
        active=[i for i in LINES if sec&(1<<i)]
        rank=matrix[active,:].rank() if active else 0
        scaleless=rank<3 or (len(active)==rank==3 and any(props[i].mass=="0" for i in active))
        if scaleless:zero.add(sec)
        else:b.v.require(sec==196 and rank==3,"Unclassified lower geometry")
        geometry.append({"sector":sec,"rank":rank,"scaleless":scaleless})
    dynamic={}
    @functools.lru_cache(maxsize=8192)
    def reduce(k):
        if k in rules:return rules[k]
        if k in candidates:return {k:sp.S.One}
        sec=cov.sector(k)
        if sec in zero:out={}
        elif sec==196 and m.shell.common.kind(k)=="factorized":
            b.a.begin_seed(red);v=sp.cancel(red.reduce(k));out={m.MASTER:v} if v else {}
        else:return {k:sp.S.One}
        dynamic[k]=out;return out
    def substituted(raw):
        out={}
        for k,c in raw.items():
            for j,v in reduce(k).items():out[j]=out.get(j,0)+c*v
        return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0}
    seen=set();rows=[];sources=[]
    points=(*p.old.POINTS,*retry.POINTS)
    engines=[exact.Trace(pt[0],candidates,deadline) for pt in p.old.POINTS]
    def add(k,ij):
        if (k,ij) in seen:return
        if time.monotonic()>=deadline:raise TimeoutError("Massless recurrence deadline")
        seen.add((k,ij));row=substituted(p.q.exact_row(k,kernel[ij],*ij))
        i=len(rows);rows.append(row);sources.append({"index":i,"seed":list(k),"operator":list(ij)})
        for e,pt in zip(engines,p.old.POINTS):e.insert_source(p.field_row(row,pt),i)
        if len(rows)%300==0:print("VP05_MASSLESS_PROGRESS",json.dumps({"rows":len(rows),"pivot_rank":[len(e.piv) for e in engines]}),flush=True)
    def source(ref):
        i=ref["index"];b.v.require(type(i)==int and 0<=i<len(sources) and ref==sources[i],"Source reference")
        k=tuple(ref["seed"]);ij=tuple(ref["operator"])
        return substituted(p.q.exact_row(k,kernel[ij],*ij))
    def check():return [e.target(TARGET) for e in engines]
    def proof(checks):
        if not all(x["candidate_only"] for x in checks):return None
        def verify(cert):
            b.v.require(cert["source_sha256"]==SHA and cert["target"]==list(TARGET) and cert["sector"]==228,"Proof scope")
            retry.m.Verifier(candidates,deadline).target_rule(cert,source,{},list(zip(p.old.POINTS,checks)))
        path=ROOT/"target.json"
        if path.exists():
            cert=b.v.load(path);verify(cert);return cert
        for pt in points:
            try:
                eng=retry.make_trace(rows,candidates,pt,deadline)
                free,direct=eng.target_trace(TARGET)
                if not set(free)<=candidates:continue
                deps=exact.dependency_order(eng.trace,direct)
                print("VP05_MASSLESS_EXACT_SLICE",json.dumps({"point":list(pt),"pivots":len(deps)}),flush=True)
                builder=exact.Exact(rows,eng,pt,deadline)
                cert,result=retry.make_certificate(builder,sources,TARGET,direct,deps,{},[],pt)
                if not set(result)<=candidates or any([[list(k),v] for k,v in sorted(builder.evalrow(result,q).items())]!=item["remainder"] for q,item in zip(p.old.POINTS,checks)):continue
            except (ValueError,ZeroDivisionError) as exc:
                print("VP05_MASSLESS_PATH_DEFERRED",str(exc),flush=True);continue
            except RuntimeError as exc:
                if str(exc) not in retry.PATH_ERRORS:raise
                print("VP05_MASSLESS_PATH_DEFERRED",str(exc),flush=True);continue
            cert["source_sha256"]=SHA;cert["sector"]=228;cert.pop("retry_source_sha256")
            verify(cert);cov.save_report(path,cert);verify(b.v.load(path));return cert
        return None
    rounds=[];cert=None
    # First scalar recurrence rows, then low-degree numerator relations.
    # d=3 here is a local auxiliary seed, not a changed standard boundary.
    for rid,(smax,dmax) in enumerate(((0,2),(1,2),(0,3),(1,3),(2,2))):
        schedule=seeds(smax,dmax)
        for k in schedule:
            b.v.require(p.q.scope(k,8,smax,dmax),"Seed envelope")
            for ij in sorted(kernel):add(k,ij)
        checks=check()
        stats={"stage":rid,"s":smax,"dots":dmax,"rows":len(rows),"candidate_only":[x["candidate_only"] for x in checks],"candidate_relations":[e.candidate_relations for e in engines],"dynamic_rules":len(dynamic)}
        path=ROOT/f"stage{rid:02d}.json"
        cov.save_report(path,{"source_sha256":SHA,"stats":stats,"sources":sources,"checks":checks,"geometry":geometry,"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())]})
        pins[str(path)]=b.v.digest(path)
        rounds.append({**stats,"sha256":pins[str(path)]})
        print("VP05_MASSLESS_STAGE",json.dumps(stats),flush=True)
        if any(e.candidate_relations for e in engines):break
        if all(x["candidate_only"] for x in checks):
            cert=proof(checks)
            if cert is not None:break
    b.r.check_pins(pins)
    result=None
    if cert:
        path=ROOT/"target.json";pins[str(path)]=b.v.digest(path)
        result={"target":list(TARGET),"remainder":cert["remainder"],"pivots":len(cert["pivots"]),"certificate_sha256":pins[str(path)],"exact_identity_verified":True}
    payload={"status":"VP05_STAGE5_SEC228_MASSLESS_NOT_RETENTION","result":result,"prior_rules":len(rules),"prior_certificates_hash_checked":23,"rounds":rounds,"geometry":geometry,"final_checks":checks,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_MASSLESS_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"verified":int(cert is not None),"unresolved":int(cert is None),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
