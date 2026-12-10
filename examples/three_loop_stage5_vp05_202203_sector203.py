"""Sector203-focused two-hop witness discovery on pinned main basis."""
import argparse,collections,functools,json,time
from examples import three_loop_stage5_vp05_202203_joint_replay as replay
from examples import three_loop_vp05_parent_inverse as inverse
from examples import three_loop_stage5_vp05_202203_parent_affine as prior
s=prior.s;b=s.b;m=s.m;p=s.p;sp=s.sp;cov=s.cov;joint=s.joint
ROOT=prior.ROOT.parent/"vp05_stage5_202203_sector203"
PREVIOUS=prior.ROOT.parent/"vp05_stage5_202203_witness_replay"
PREVIOUS_REPORT=PREVIOUS/"report_1796862072416609600.json"
PREVIOUS_SHA="14626baf962c60f71299431bd6774857277c02e1804a010955dad9988cbf382f"
INITIAL_CHECKPOINT=PREVIOUS/"checkpoint_1796862071152730300.json"
INITIAL_SHA="0df7c56aae3909422bd87668c4cbe88f338485ac880e39b17d380d7e7edcdc65"
ELIM_CAP=6000000
PROBE_CAP=60000000
BASELINE=replay.ROOT/"report_1796818803634608500.json"
BASELINE_SHA="132d545113286c1c286439acb98c80ce3ed47f9a2c45ccd94608b26a565e5e7e"
SOURCE=prior.ROOT/"report_1796816194363796400.json"
SHA="75ca481ec795362dfaa36de71e962c7f04fd0b3e4e7c3f369824ee78c15dca7f"
class Cap(RuntimeError):pass
class Engine(p.Echelon):
    def __init__(self,*args):
        super().__init__(*args);self.max_fill=0;self.probe_ops=0;self.probing=False;self.memory_at=0
    def telemetry(self):
        return {"ops":self.ops,"probe_ops":self.probe_ops,"terms":self.terms,"rank":len(self.piv),"max_fill":self.max_fill,"candidate_relations":self.candidate_relations}
    def guard(self,row):
        self.max_fill=max(self.max_fill,len(row))
        exceeded=[k for k,v,limit in (("probe_ops",self.probe_ops,PROBE_CAP),("ops",self.ops,ELIM_CAP),("terms",self.terms,p.MAX_TERMS),("fill",len(row),p.MAX_FILL)) if v>limit]
        if exceeded:raise Cap(",".join(exceeded))
        if time.monotonic()>=self.deadline:raise TimeoutError("Parent modular budget")
        counter=self.probe_ops+self.ops
        if counter>=self.memory_at:
            b.f.e.b.a.memory()
            self.memory_at=counter+1024
    def subtract(self,row,pivot,c):
        for k,v in pivot.items():
            val=(row.get(k,0)-c*v)%self.p
            if val:row[k]=val
            else:row.pop(k,None)
        if self.probing:self.probe_ops+=len(pivot)
        else:self.ops+=len(pivot)
        self.guard(row)
    def probe(self,row):
        self.probing=True
        try:return inverse.normal(row,self)
        finally:self.probing=False
# Auxiliary pivots carry explicit coefficients of original probe rows.
# Only source rows, never point-specific linear combinations, enter main IBP.
class Auxiliary:
    def __init__(self,engine,residuals,candidates):
        self.e=engine;self.residuals=set(residuals);self.candidates=candidates
        self.piv={};self.terms=0;self.relations=[]
    def insert(self,normal,index):
        row=dict(normal);trace={index:1};e=self.e;prime=e.p
        def subtract(dst,src,c):
            for k,v in src.items():
                val=(dst.get(k,0)-c*v)%prime
                if val:dst[k]=val
                else:dst.pop(k,None)
            e.probe_ops+=len(src)
            e.guard(dst)
        while row:
            e.guard(row)
            nuisance=set(row)-self.residuals-self.candidates
            residual=set(row)&self.residuals
            if not nuisance and not residual:
                self.relations.append({"kind":"candidate_relation","row":row,"trace":trace});return
            lead=max(nuisance or residual)
            if lead in self.piv:
                pr,pt=self.piv[lead];c=row[lead]
                subtract(row,pr,c);subtract(trace,pt,c)
                continue
            inv=pow(row[lead],-1,prime)
            row={k:v*inv%prime for k,v in row.items()}
            trace={k:v*inv%prime for k,v in trace.items()}
            added=len(row)+len(trace)
            if self.terms+added+e.terms>p.MAX_TERMS:raise Cap("auxiliary_terms")
            self.terms+=added
            self.piv[lead]=(row,trace)
            if not nuisance:self.relations.append({"kind":"residual_relation","row":row,"trace":trace})
            return
    def stats(self):
        return {"rank":len(self.piv),"terms":self.terms,
                "residual_rank":sum(r["kind"]=="residual_relation" for r in self.relations),
                "candidate_relations":sum(r["kind"]=="candidate_relation" for r in self.relations)}
def certificate(rel,pool,point):
    return {"kind":rel["kind"],"point":list(point),
            "row":[[list(k),v] for k,v in sorted(rel["row"].items())],
            "sources":[[list(pool[i][0]),list(pool[i][1]),v] for i,v in sorted(rel["trace"].items())]}
def choose_support(aux,pool,count,limit):
    # Choose unions of source supports witnessed at both points; no assumption
    # that finite-field coefficients agree between points.
    maps=[]
    for a in aux:
        records=[]
        for rel in a.relations:
            hit=set(rel["row"])&set(count)
            support=frozenset(rel["trace"])
            if len(support)<=limit and (hit or rel["kind"]=="candidate_relation"):
                records.append((hit,support,rel))
        maps.append(records)
    pairs=[]
    for h,u,r in maps[0]:
        for j,v,t in maps[1]:
            union=u|v
            common=h&j
            if len(union)>limit:continue
            conflict=r["kind"]==t["kind"]=="candidate_relation"
            if not common and not conflict:continue
            score=(int(conflict),sum(count[k] for k in common),len(common),-len(union))
            pairs.append((score,tuple(sorted(union)),r,t))
    if not pairs:return [],[]
    _,indices,r,t=max(pairs,key=lambda x:(x[0],tuple(-i for i in x[1])))
    return [pool[i] for i in indices],[r,t]

def frontier_weights(normals,residuals,candidates):
    # Nuisance columns linked to residuals at both sample points.
    hits=[set(r)&set(residuals) for r in normals]
    if not all(hits):return {}
    common=set(normals[0])&set(normals[1])-set(residuals)-set(candidates)
    return {k:sum(residuals[j] for j in hits[0])+sum(residuals[j] for j in hits[1]) for k in common}

def inverse_proposals(frontier,kernel,seen,sector,scope):
    proposals=collections.defaultdict(int)
    for target,weight in sorted(frontier.items()):
        if cov.sector(target)!=sector:continue
        for k,ijs in inverse.inverse_seeds(target,kernel).items():
            if cov.sector(k)!=sector or not scope(k,8,6,2):continue
            for ij in ijs:
                if (k,ij) not in seen:proposals[k,ij]+=weight
    return sorted(proposals,key=lambda x:(-proposals[x],sum(abs(v) for v in x[0]),x))

def dependency_inventory(checks,candidates):
    out=[]
    for point_checks in checks:
        by_target=[]
        for item in point_checks:
            if cov.sector(tuple(item["target"]))!=203:continue
            deps=collections.Counter(cov.sector(tuple(k)) for k,v in item["remainder"] if v and tuple(k) not in candidates)
            by_target.append({"target":item["target"],"residual_sectors":dict(sorted((str(k),v) for k,v in deps.items()))})
        out.append(by_target)
    return out

def sector203_witnesses(aux,pool,points,focus):
    # Store full support without an arbitrary source-count acceptance cap.
    return [[certificate(r,pool,pt) for r in a.relations if r["kind"]=="candidate_relation" or set(r["row"])&set(focus)] for a,pt in zip(aux,points)]

def validate_sources(saved,kernel):
    b.v.require(len(saved)==5460,"Source count")
    seen=set();out=[]
    for i,ref in enumerate(saved):
        k=tuple(ref["seed"]);ij=tuple(ref["operator"])
        b.v.require(ref["index"]==i and ij in kernel and cov.sector(k)&203==cov.sector(k) and p.q.scope(k,8,6,2) and (k,ij) not in seen,"Source scope")
        seen.add((k,ij));out.append((k,ij))
    return out
def evaluate(engine,targets,reduce,point,candidates):
    result=[]
    for k in targets:
        row={}
        for j,c in p.field_row(reduce(k),point).items():
            for h,v in engine.target(j)["remainder"]:
                h=tuple(h);row[h]=(row.get(h,0)+c*v)%point[0]
        row={h:v for h,v in row.items() if v}
        result.append({"target":list(k),"candidate_only":set(row)<=candidates,"remainder":[[list(h),v] for h,v in sorted(row.items())]})
    return result
def run(args):
    start=time.monotonic();deadline=start+args.seconds-60
    pins={str(SOURCE):SHA,str(BASELINE):BASELINE_SHA,str(PREVIOUS_REPORT):PREVIOUS_SHA,str(INITIAL_CHECKPOINT):INITIAL_SHA};b.r.check_pins(pins)
    previous=b.v.load(PREVIOUS_REPORT);initial_checkpoint=b.v.load(INITIAL_CHECKPOINT)
    b.v.require(previous["stop"] is None and previous["witness_rank_verified"] and len(previous["extra_sources"])==461 and initial_checkpoint["extra_sources"]==previous["extra_sources"] and initial_checkpoint["checks"]==previous["final_checks"] and previous["rounds"][-1]["sha256"]==INITIAL_SHA,"Prior witness replay scope")
    pins.update(previous["evidence"]);pins[str(PREVIOUS_REPORT)]=PREVIOUS_SHA;pins[str(INITIAL_CHECKPOINT)]=INITIAL_SHA
    baseline=b.v.load(BASELINE)
    b.v.require(baseline["completed_rows"]==5460 and baseline["stop"] is None,"Baseline scope")
    pins.update(baseline["evidence"]);pins[str(BASELINE)]=BASELINE_SHA
    report=b.v.load(SOURCE);pins.update(report["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(report["status"]=="VP05_STAGE5_PARENT_AFFINE_NOT_RETENTION" and report["integrated_rule_count"]==139 and not report["new_rules"] and not report["budget_stop"],"Source scope")
    boundary=b.v.load(s.lower.SOURCE)
    b.v.require(pins.get(str(s.lower.SOURCE))==s.lower.SHA,"Boundary pin")
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidate scope")
    rules={tuple(k):s.lower.decode(v) for k,v in report["integrated_rules"]}
    b.v.require(len(rules)==139 and all(set(v)<=candidates for v in rules.values()),"Rule scope")
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    checkpoint=joint.ROOT/"round03.json"
    b.v.require(str(checkpoint) in pins,"Round03 pin")
    saved=b.v.load(checkpoint)
    b.v.require(saved["source_sha256"]==joint.SHA and saved["stats"]["round"]==3 and saved["stats"]["rows"]==5460 and saved["stats"]["dynamic_rules"]==1796,"Round03 scope")
    sources=validate_sources(saved["sources"],kernel)
    targets=[tuple(x["target"]) for x in report["final_checks"][0]]
    b.v.require(len(set(targets))==64 and targets==[tuple(x["target"]) for x in report["final_checks"][1]] and targets==[tuple(x["target"]) for x in saved["checks"][0]],"Target scope")
    b.v.require([cov.sector(k) for k in targets]==[202]*32+[203]*32,"Target sectors")
    before=joint.count_residuals(report["final_checks"],candidates)
    b.v.require(collections.Counter(cov.sector(k) for k in before)=={202:16,203:15},"Residual scope")
    momenta=[b.f.a.momentum(x) for x in props]
    matrix=sp.Matrix([[v.coeff(x) for x in m.old.MOM[:3]] for v in momenta])
    masses=[x.mass for x in props]
    geometry={sec:joint.classify(matrix,masses,sec) for sec in range(204) if sec&203==sec}
    reducers={};dynamic={}
    @functools.lru_cache(maxsize=8192)
    def reduce(k):
        if k in rules:return rules[k]
        if k in candidates:return {k:sp.S.One}
        sec=cov.sector(k);tag=geometry.get(sec,"other")
        if tag=="zero":out={}
        elif tag=="factorized" and sum(-x for x in k if x<0)<=b.f.MAX_DEGREE and sum(max(x-1,0) for x in k)<=b.f.MAX_DOTS:
            if sec not in reducers:
                active=[i for i in range(12) if sec&(1<<i)]
                if abs(matrix[active,:].det())!=1:return {k:sp.S.One}
                rd=b.f.Reducer(props,sec,deadline);b.a.begin_seed(rd)
                b.v.require(rd.reduce(b.f.scalar(sec))==1,"Factorized scalar normalization")
                reducers[sec]=rd
            rd=reducers[sec];b.a.begin_seed(rd);v=sp.cancel(rd.reduce(k));out={m.MASTER:v} if v else {}
        else:return {k:sp.S.One}
        dynamic[k]=out;return out
    def substitute(raw):
        out={}
        for k,c in raw.items():
            for j,v in reduce(k).items():out[j]=out.get(j,0)+c*v
        return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0}
    engines=[Engine(pt[0],candidates,deadline) for pt in p.old.POINTS]
    completed=0;stop=None;checks=None;rounds=[];extra=[];seen=set(sources);probed=set();resume_checks=None;sweeps=[];pool=[];aux=[];frontier=collections.Counter();dependency=[];direct_complete=False;direct_stats={};focus={}
    ROOT.mkdir(exist_ok=True)
    path=INITIAL_CHECKPOINT
    expected=INITIAL_SHA
    b.v.require(b.v.digest(path)==expected,"Resume pin")
    saved_resume=b.v.load(path)
    b.v.require(saved_resume["baseline_sha256"]==BASELINE_SHA,"Resume baseline")
    pins[str(path)]=expected
    extra=[(tuple(k),tuple(ij)) for k,ij in saved_resume["extra_sources"]]
    resume_checks=saved_resume["checks"]
    b.v.require(extra[:461]==[(tuple(k),tuple(ij)) for k,ij in previous["extra_sources"]] and len(set(extra))==len(extra) and not set(extra)&seen and all(ij in kernel and cov.sector(k) in (202,203) and p.q.scope(k,8,6,2) for k,ij in extra),"Resume scope")
    def add(k,ij):
        row=substitute(p.q.exact_row(k,kernel[ij],*ij))
        for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(row,pt))
    def evaluate_all():
        return [evaluate(e,targets,reduce,pt,candidates) for e,pt in zip(engines,p.old.POINTS)]
    def record(rid,stats):
        ch=evaluate_all();cnt=joint.count_residuals(ch,candidates)
        item={"round":rid,"extra_rows":len(extra),"residuals":len(cnt),"residual_occurrences":sum(cnt.values()),"residual_sectors":dict(collections.Counter(str(cov.sector(k)) for k in cnt)),"ready":[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(ch[0][i:i+32],ch[1][i:i+32])) for i in (0,32)],"telemetry":[e.telemetry() for e in engines],**stats}
        path=ROOT/f"checkpoint_{time.time_ns()}.json"
        cov.save_report(path,{"baseline_sha256":BASELINE_SHA,"extra_sources":[[list(k),list(ij)] for k,ij in extra],"stats":item,"checks":ch})
        item["checkpoint"]=str(path);item["sha256"]=b.v.digest(path)
        rounds.append(item);print("VP05_SECTOR203_ROUND",json.dumps(item),flush=True)
        return ch,cnt
    try:
        for k,ij in sources:
            if time.monotonic()>=deadline:raise TimeoutError("Replay budget")
            row=substitute(p.q.exact_row(k,kernel[ij],*ij))
            for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(row,pt))
            completed+=1
            if completed%500==0:print("VP05_JOINT_REPLAY_PROGRESS",json.dumps({"rows":completed,"telemetry":[e.telemetry() for e in engines]}),flush=True)
        initial=evaluate_all()
        b.v.require(initial==baseline["final_checks"],"Baseline replay mismatch")
        for k,ij in extra:add(k,ij);seen.add((k,ij))
        b.v.require(evaluate_all()==resume_checks,"Resume diagnostic replay mismatch")
        checks,count=record(0,{"replayed":True})
        b.v.require(len(count)==22 and sum(count.values())==636 and len(extra)==461 and all(len(e.piv)==4766 and not e.candidate_relations for e in engines),"Initial diagnostic scope")
        dependency=dependency_inventory(checks,candidates)
        print("VP05_SECTOR203_DEPENDENCY",json.dumps(dependency),flush=True)
        focus={k:v for k,v in count.items() if cov.sector(k)==203}
        b.v.require(len(focus)==15,"Sector203 residual scope")
        # Only the sector203 residual block is protected from nuisance-first
        # elimination. Sector202 residuals are nuisance columns in this pass.
        pool=[];aux=[Auxiliary(e,focus,candidates) for e in engines]
        def probe_one(k,ij,raw,first):
            normals=[e.probe(p.field_row(substitute(raw),pt)) for pt,e in zip(p.old.POINTS,engines)]
            if not any(normals):return
            i=len(pool);pool.append((k,ij))
            for a,normal in zip(aux,normals):a.insert(normal,i)
            if first:frontier.update(frontier_weights(normals,focus,candidates))
        # Rebuild direct inverse span on the latest main basis, not the old
        # mixed-sector pool. Allow lower-sector sources in second hop only
        # when their nuisance columns actually occur in the direct span.
        order=inverse_proposals(focus,kernel,seen,203,p.q.scope)
        for k,ij in order:
            if time.monotonic()>=deadline:raise TimeoutError("Direct sector203 probe budget")
            probed.add((k,ij))
            raw=p.q.exact_row(k,kernel[ij],*ij)
            if not set(raw)&set(focus):continue
            probe_one(k,ij,raw,True)
            if len(pool)%256==0 and pool:print("VP05_SECTOR203_DIRECT_PROGRESS",json.dumps({"pool":len(pool),"auxiliary":[a.stats() for a in aux]}),flush=True)
        direct_complete=True
        direct_stats={"proposals":len(order),"pool":len(pool),"frontier_columns":len(frontier),"auxiliary":[a.stats() for a in aux]}
        print("VP05_SECTOR203_DIRECT",json.dumps(direct_stats),flush=True)
        for rid in range(1,args.rounds+1):
            if any(a.stats()["candidate_relations"] for a in aux):
                stop="candidate_relation_review";break
            if all(any(r["kind"]=="residual_relation" and set(r["row"])&set(focus) for r in a.relations) for a in aux):
                stop="sector203_witness_found";break
            tested=0;total=0;previous_pool=len(pool)
            # Sector203 receives the full per-batch quota. A bounded lower
            # sector lane is used only for linked nuisance columns.
            for sec,quota in ((203,args.probes),(202,max(1,args.probes//4))):
                keys=sorted((k for k in frontier if cov.sector(k)==sec),key=lambda k:(-frontier[k],sum(abs(v) for v in k),k))[:args.frontier]
                linked={k:frontier[k] for k in keys}
                order=inverse_proposals(linked,kernel,seen|probed,sec,p.q.scope)
                total+=len(order)
                for k,ij in order[:quota]:
                    if time.monotonic()>=deadline:raise TimeoutError("Sector203 second-hop budget")
                    probed.add((k,ij))
                    raw=p.q.exact_row(k,kernel[ij],*ij)
                    if not set(raw)&set(linked):continue
                    tested+=1
                    probe_one(k,ij,raw,False)
            stats={"batch":rid,"proposals":total,"tested":tested,"pool":len(pool),"pool_added":len(pool)-previous_pool,"frontier_columns":len(frontier),"auxiliary":[a.stats() for a in aux],"probed_total":len(probed)}
            sweeps.append(stats);print("VP05_SECTOR203_PROBE",json.dumps(stats),flush=True)
            if any(a.stats()["candidate_relations"] for a in aux):
                stop="candidate_relation_review";break
            if all(any(r["kind"]=="residual_relation" and set(r["row"])&set(focus) for r in a.relations) for a in aux):
                stop="sector203_witness_found";break
            if not total:stop="bounded_frontier_exhaustion";break

    except Cap as exc:stop="modular_cap:"+str(exc)
    except TimeoutError:stop="time_budget"
    remaining=joint.count_residuals(checks,candidates) if checks is not None else None
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)] if checks is not None else None
    if stop is None and checks is not None and count and not any(e.candidate_relations for e in engines):stop="round_limit"
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_SECTOR203_NOT_RETENTION","baseline_sha256":BASELINE_SHA,"rounds":rounds,"sweeps":sweeps,"dependency_inventory":dependency,"direct_complete":direct_complete,"direct_stats":direct_stats,"frontier":[[list(k),v] for k,v in sorted(frontier.items())],"unfinished_pool":[[list(k),list(ij)] for k,ij in pool],"unfinished_auxiliary":[a.stats() for a in aux],"unfinished_witnesses":sector203_witnesses(aux,pool,p.old.POINTS,focus),"extra_sources":[[list(k),list(ij)] for k,ij in extra],"checks_from_last_completed_round":True,"completed_rows":completed,"expected_rows":5460,"stop":stop,"telemetry":[e.telemetry() for e in engines],"ready":ready,"remaining":[[list(k),v] for k,v in sorted(remaining.items())] if remaining is not None else None,"final_checks":checks,"sources":saved["sources"],"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())],"integrated_rule_count":139,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_SECTOR203_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"rows":completed,"stop":stop,"ready":ready,"residuals":len(remaining) if remaining is not None else None,"telemetry":payload["telemetry"],"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        ap=argparse.ArgumentParser();ap.add_argument("--seconds",type=int,default=3600);ap.add_argument("--rounds",type=int,default=20);ap.add_argument("--probes",type=int,default=256);ap.add_argument("--frontier",type=int,default=64);args=ap.parse_args()
        b.v.require(300<=args.seconds<=3600 and 1<=args.rounds<=20 and 1<=args.probes<=256 and 1<=args.frontier<=128,"Arguments")
        run(args)
if __name__=="__main__":main()
