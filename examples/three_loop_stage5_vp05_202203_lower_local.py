"""Local scalar IBP proofs for the three remaining lower-sector residuals."""
import collections,functools,json,time
from pathlib import Path
from examples import three_loop_stage5_vp05_202203_lower_identity as prev
joint=prev.joint;prior=joint.prior;m=prev.m;b=prev.b;p=prev.p;sp=prev.sp;cov=prev.cov;front=prev.front;pilot=prev.pilot;lower=prev.lower
identity=prev.identity;retry=prior.retry;exact=prior.exact
ROOT=prev.ROOT.parent/"vp05_stage5_202203_lower_local"
SOURCE=prev.ROOT/"report_1796806549423167400.json"
SHA="019f55f6db659824bbd79738e862a70fc1f7d9e1b037456bff3266c54a831963"
TARGETS={201:(1,0,0,1,0,0,1,2,0,0,0,0),75:(1,1,0,1,0,0,1,0,0,0,0,0),139:(1,1,0,1,0,0,0,1,0,0,0,0)}
SHELLS=((0,1),(0,2),(1,1),(1,2),(0,3))
class LocalCap(RuntimeError):pass
class Trace(exact.Trace):
    def __init__(self,*args):
        super().__init__(*args);self.max_fill=0
    def telemetry(self):
        return {"ops":self.ops,"terms":self.terms,"max_fill":self.max_fill,"rank":len(self.piv),"limits":{"ops":p.MAX_OPS,"terms":p.MAX_TERMS,"fill":p.MAX_FILL}}
    def guard(self,row):
        self.max_fill=max(self.max_fill,len(row))
        exceeded=[name for name,val,limit in (("ops",self.ops,p.MAX_OPS),("fill",len(row),p.MAX_FILL),("terms",self.terms,p.MAX_TERMS)) if val>limit]
        if exceeded:
            print("VP05_LOWER_LOCAL_CAP",json.dumps({"exceeded":exceeded,**self.telemetry()}),flush=True)
            raise LocalCap(",".join(exceeded))
        super().guard(row)
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    report=b.v.load(SOURCE);pins.update(report["evidence"]);b.r.check_pins(pins)
    b.v.require(report["status"]=="VP05_STAGE5_202203_LOWER_IDENTITY_NOT_RETENTION" and report["ready"]==[1,1] and len(report["remaining"])==34,"Identity report scope")
    b.v.require(pins.get(str(joint.SOURCE))==joint.SHA,"Frontier report pin")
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
    b.v.require({tuple(k) for k,n in report["remaining"] if cov.sector(k) not in (202,203)}==set(TARGETS.values()),"Target scope")
    momenta=[b.f.a.momentum(x) for x in props];matrix=sp.Matrix([[v.coeff(x) for x in m.old.MOM[:3]] for v in momenta])
    masses=[x.mass for x in props]
    ROOT.mkdir(exist_ok=True);results=[];new={}
    for sec,target in TARGETS.items():
        if time.monotonic()>=deadline:break
        geometry={s:joint.classify(matrix,masses,s) for s in range(sec+1) if s&sec==s}
        reducers={};dynamic={}
        # Keep substitution inventory fixed during a job, including later replay.
        active_rules=dict(rules)
        @functools.lru_cache(maxsize=8192)
        def reduce(k):
            if k in active_rules:return active_rules[k]
            if k in candidates:return {k:sp.S.One}
            mask=cov.sector(k);tag=geometry.get(mask,"other")
            if tag=="zero":out={}
            elif tag=="factorized" and sum(-x for x in k if x<0)<=b.f.MAX_DEGREE and sum(max(x-1,0) for x in k)<=b.f.MAX_DOTS:
                if mask not in reducers:
                    lines=[i for i in range(12) if mask&(1<<i)]
                    if abs(matrix[lines,:].det())!=1:return {k:sp.S.One}
                    rd=b.f.Reducer(props,mask,deadline);b.a.begin_seed(rd)
                    b.v.require(rd.reduce(b.f.scalar(mask))==1,"Tadpole normalization")
                    reducers[mask]=rd
                rd=reducers[mask];b.a.begin_seed(rd);v=sp.cancel(rd.reduce(k));out={m.MASTER:v} if v else {}
            else:return {k:sp.S.One}
            dynamic[k]=out;return out
        def sub(raw):
            out={}
            for k,c in raw.items():
                for j,v in reduce(k).items():out[j]=out.get(j,0)+c*v
            return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0}
        rows=[];sources=[];seen=set();rounds=[];checks=[];cert=None;stop=None
        engines=[Trace(pt[0],candidates,deadline) for pt in p.old.POINTS]
        def source(ref):
            i=ref["index"];b.v.require(type(i)==int and 0<=i<len(sources) and sources[i]==ref,"Source reference")
            k=tuple(ref["seed"]);ij=tuple(ref["operator"])
            return sub(p.q.exact_row(k,kernel[ij],*ij))
        def verify(obj):
            b.v.require(obj["source_sha256"]==SHA and obj["target"]==list(target) and obj["sector"]==sec,"Certificate scope")
            retry.m.Verifier(candidates,deadline).target_rule(obj,source,{},list(zip(p.old.POINTS,checks)))
        try:
            for rid,(smax,dmax) in enumerate(SHELLS):
                # Proper subsectors are analytically eliminated when possible.
                # No arbitrary deletion of remaining lower integrals.
                for k in prior.seed_shell(sec,smax,dmax):
                    if k in seen:continue
                    seen.add(k)
                    for ij in sorted(kernel):
                        row=sub(p.q.exact_row(k,kernel[ij],*ij));i=len(rows);rows.append(row)
                        sources.append({"index":i,"seed":list(k),"operator":list(ij)})
                        for e,pt in zip(engines,p.old.POINTS):e.insert_source(p.field_row(row,pt),i)
                checks=[e.target(target) for e in engines]
                stats={"sector":sec,"stage":rid,"s":smax,"dots":dmax,"rows":len(rows),"candidate_only":[x["candidate_only"] for x in checks],"candidate_relations":[e.candidate_relations for e in engines],"telemetry":[e.telemetry() for e in engines],"dynamic_rules":len(dynamic)}
                path=ROOT/f"sec{sec}_stage{rid:02d}.json"
                cov.save_report(path,{"source_sha256":SHA,"stats":stats,"sources":sources,"checks":checks,"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())]})
                pins[str(path)]=b.v.digest(path);rounds.append({**stats,"sha256":pins[str(path)]})
                print("VP05_LOWER_LOCAL_STAGE",json.dumps(stats),flush=True)
                if any(e.candidate_relations for e in engines):stop="candidate_relation";break
                if not all(x["candidate_only"] for x in checks):continue
                dest=ROOT/f"sec{sec}_target.json"
                if dest.exists():
                    saved_cert=b.v.load(dest);verify(saved_cert);cert=saved_cert;break
                for pt in (*p.old.POINTS,*retry.POINTS):
                    try:
                        eng=engines[p.old.POINTS.index(pt)] if pt in p.old.POINTS else retry.make_trace(rows,candidates,pt,deadline)
                        free,direct=eng.target_trace(target)
                        if not set(free)<=candidates:continue
                        deps=exact.dependency_order(eng.trace,direct)
                        builder=exact.Exact(rows,eng,pt,deadline)
                        obj,result=retry.make_certificate(builder,sources,target,direct,deps,{},[],pt)
                        if not set(result)<=candidates or any([[list(k),v] for k,v in sorted(builder.evalrow(result,q).items())]!=item["remainder"] for q,item in zip(p.old.POINTS,checks)):continue
                    except (ValueError,ZeroDivisionError) as exc:
                        print("VP05_LOWER_LOCAL_PATH",str(exc),flush=True);continue
                    except RuntimeError as exc:
                        if str(exc) in ("Parent modular cap","Exact size cap","Exact operation/fill cap","Exact coefficient size cap"):
                            print("VP05_LOWER_LOCAL_PATH_CAP",json.dumps({"point":list(pt),"reason":str(exc)}),flush=True);continue
                        if str(exc) not in retry.PATH_ERRORS:raise
                        print("VP05_LOWER_LOCAL_PATH",str(exc),flush=True);continue
                    obj["source_sha256"]=SHA;obj["sector"]=sec;obj.pop("retry_source_sha256")
                    verify(obj);cov.save_report(dest,obj);saved_cert=b.v.load(dest);verify(saved_cert);cert=saved_cert;break
                if cert is not None:break
        except LocalCap as exc:stop="modular_cap:"+str(exc)
        except TimeoutError:stop="time_budget"
        result=None
        if cert is not None:
            dest=ROOT/f"sec{sec}_target.json";pins[str(dest)]=b.v.digest(dest)
            rr=lower.decode(cert["remainder"]);lower.add(rules,target,rr,candidates);new[target]=rr
            result={"target":list(target),"remainder":cert["remainder"],"certificate_sha256":pins[str(dest)],"pivots":len(cert["pivots"]),"exact_identity_verified":True}
        item={"sector":sec,"target":list(target),"rounds":rounds,"result":result,"stop":stop,"last_completed_checks":checks if rounds else [],"telemetry":[e.telemetry() for e in engines]}
        results.append(item);print("VP05_LOWER_LOCAL_RESULT",json.dumps({"sector":sec,"verified":result is not None,"stop":stop}),flush=True)
        if stop=="time_budget":break
    final=prev.apply(report["final_checks"],new,candidates)
    remaining=joint.count_residuals(final,candidates)
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(final[0][i:i+32],final[1][i:i+32])) for i in (0,32)]
    b.r.check_pins(pins)
    payload={"status":"VP05_STAGE5_202203_LOWER_LOCAL_NOT_RETENTION","jobs":results,"rules":[[list(k),p.encode(v)] for k,v in sorted(new.items())],"remaining":[[list(k),n] for k,n in sorted(remaining.items())],"ready":ready,"final_checks":final,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_LOWER_LOCAL_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"verified":len(new),"unresolved":3-len(new),"ready":ready,"residuals":len(remaining),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
