"""Replay only the pinned two-hop witness supports; no auxiliary search."""
import argparse,collections,functools,json,time
from examples import three_loop_stage5_vp05_202203_joint_replay as replay
from examples import three_loop_vp05_parent_inverse as inverse
from examples import three_loop_stage5_vp05_202203_parent_affine as prior
s=prior.s;b=s.b;m=s.m;p=s.p;sp=s.sp;cov=s.cov;joint=s.joint
ROOT=prior.ROOT.parent/"vp05_stage5_202203_witness_replay"
PREVIOUS=prior.ROOT.parent/"vp05_stage5_202203_two_hop"
PREVIOUS_REPORT=PREVIOUS/"report_1796861052637697600.json"
PREVIOUS_SHA="3b8d6c58ecf96dc32b4e92cd8318758892ea5a069248905d422eccba8ac063d3"
INITIAL_CHECKPOINT=PREVIOUS/"checkpoint_1796859770206871500.json"
INITIAL_SHA="9ad78832c11b677509bd89558e6f48c5de6d6a47b510260173323f0ec2c206d0"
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
def linear_combination(rows,prime,guard=lambda row:None):
    result={}
    for row,c in rows:
        for k,v in row.items():
            value=(result.get(k,0)+c*v)%prime
            if value:result[k]=value
            else:result.pop(k,None)
        guard(result)
    return result

def independent_rank(rows,prime):
    piv={}
    for row in rows:
        row=dict(row)
        while row:
            k=max(row)
            if k not in piv:
                inv=pow(row[k],-1,prime)
                piv[k]={j:v*inv%prime for j,v in row.items()}
                break
            row=linear_combination([(row,1),(piv[k],-row[k])],prime)
    return len(piv)

def decode_witness(witness,point,residuals,candidates,allowed):
    prime=point[0]
    b.v.require(witness["kind"]=="residual_relation" and witness["point"]==list(point),"Witness type/point")
    row={tuple(k):v for k,v in witness["row"]}
    trace={(tuple(k),tuple(ij)):v for k,ij,v in witness["sources"]}
    b.v.require(len(row)==len(witness["row"]) and len(trace)==len(witness["sources"]) and all(type(v) is int and 0<v<prime for v in list(row.values())+list(trace.values())),"Witness coefficient scope")
    b.v.require(set(trace)<=allowed and set(row)<=residuals|candidates and bool(set(row)&residuals),"Witness support scope")
    return row,trace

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
    b.v.require(previous["stop"]=="modular_cap:auxiliary_terms" and len(previous["extra_sources"])==359 and initial_checkpoint["extra_sources"]==previous["extra_sources"] and initial_checkpoint["checks"]==previous["final_checks"] and previous["rounds"][-1]["sha256"]==INITIAL_SHA,"Prior two-hop scope")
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
    completed=0;stop=None;checks=None;rounds=[];extra=[];seen=set(sources);resume_checks=None;verified=[];support=[];post_replay=[];planned_rows=0
    ROOT.mkdir(exist_ok=True)
    path=INITIAL_CHECKPOINT
    expected=INITIAL_SHA
    b.v.require(b.v.digest(path)==expected,"Resume pin")
    saved_resume=b.v.load(path)
    b.v.require(saved_resume["baseline_sha256"]==BASELINE_SHA,"Resume baseline")
    pins[str(path)]=expected
    extra=[(tuple(k),tuple(ij)) for k,ij in saved_resume["extra_sources"]]
    resume_checks=saved_resume["checks"]
    b.v.require(extra[:359]==[(tuple(k),tuple(ij)) for k,ij in previous["extra_sources"]] and len(set(extra))==len(extra) and not set(extra)&seen and all(ij in kernel and cov.sector(k) in (202,203) and p.q.scope(k,8,6,2) for k,ij in extra),"Resume scope")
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
        rounds.append(item);print("VP05_WITNESS_ROUND",json.dumps(item),flush=True)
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
        b.v.require(len(count)==25 and sum(count.values())==734 and len(extra)==359 and all(len(e.piv)==4664 and not e.candidate_relations for e in engines),"Initial diagnostic scope")
        pinned_pool=[(tuple(k),tuple(ij)) for k,ij in previous["unfinished_pool"]]
        allowed=set(pinned_pool)
        b.v.require(len(pinned_pool)==len(allowed)==5493 and not allowed&seen and all(ij in kernel and cov.sector(k) in (202,203) and p.q.scope(k,8,6,2) for k,ij in allowed),"Pinned pool scope")
        witnesses=previous["unfinished_witnesses"]
        b.v.require(len(witnesses)==len(engines)==2 and all(len(w)==3 for w in witnesses),"Witness count")
        decoded=[[decode_witness(w,pt,set(count),candidates,allowed) for w in ws] for pt,ws in zip(p.old.POINTS,witnesses)]
        for rs in decoded:
            b.v.require([len(trace) for row,trace in rs]==[53,79,102],"Witness source counts")
            b.v.require(all(all(cov.sector(k)==202 for k in set(row)&set(count)) for row,trace in rs),"Witness residual sector")
        b.v.require(all(set(r[1])==set(t[1]) for r,t in zip(*decoded)),"Point support mismatch")
        union=set().union(*(set(trace) for rs in decoded for row,trace in rs))
        b.v.require(len(union)==102,"Witness union count")
        support=[ref for ref in pinned_pool if ref in union]
        planned_rows=len(support)
        # Regenerate exact source rows, then independently evaluate their
        # normal forms on the unchanged main basis at each sample point.
        # Cache only 102 exact substituted rows, not 5493 auxiliary rows.
        exact={}
        for k,ij in support:
            if time.monotonic()>=deadline:raise TimeoutError("Witness regeneration")
            exact[k,ij]=substitute(p.q.exact_row(k,kernel[ij],*ij))
        for e,pt,rs in zip(engines,p.old.POINTS,decoded):
            normals={}
            normal_terms=0
            for ref in support:
                normal=e.probe(p.field_row(exact[ref],pt))
                normal_terms+=len(normal)
                if normal_terms+e.terms>p.MAX_TERMS:raise Cap("witness_normal_terms")
                normals[ref]=normal
            for index,(row,trace) in enumerate(rs):
                def guard(cur):
                    e.probe_ops+=len(cur);e.guard(cur)
                actual=linear_combination(((normals[ref],c) for ref,c in trace.items()),e.p,guard)
                b.v.require(actual==row,"Independent witness replay mismatch")
                item={"point":list(pt),"index":index+1,"sources":len(trace),"row_terms":len(row),"verified":True}
                verified.append(item);print("VP05_WITNESS_REPLAY",json.dumps(item),flush=True)
            b.v.require(independent_rank([{k:v for k,v in row.items() if k in count} for row,trace in rs],e.p)==3,"Residual witness rank")
            del normals
        b.v.require(len(verified)==6,"All witness replays required before insertion")
        # Insert original rows only. A guard stop can leave an uncommitted
        # partial batch; round0 remains the last completed checkpoint.
        for k,ij in support:
            for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(exact[k,ij],pt))
            extra.append((k,ij));seen.add((k,ij))
            if (len(extra)-359)%16==0:print("VP05_WITNESS_INSERT",json.dumps({"inserted":len(extra)-359,"telemetry":[e.telemetry() for e in engines]}),flush=True)
        b.v.require(len(extra)==461,"Insertion count")
        # Every saved relation must vanish modulo the enlarged main basis.
        for e,pt,rs in zip(engines,p.old.POINTS,decoded):
            for index,(row,trace) in enumerate(rs):
                rem=e.probe(row)
                b.v.require(not rem,"Post-insertion witness remainder")
                post_replay.append({"point":list(pt),"index":index+1,"zero_remainder":True})
        checks,count=record(1,{"verified_witnesses":len(verified),"post_replay":len(post_replay),"selected":len(support)})

    except Cap as exc:stop="modular_cap:"+str(exc)
    except TimeoutError:stop="time_budget"
    remaining=joint.count_residuals(checks,candidates) if checks is not None else None
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)] if checks is not None else None

    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_WITNESS_REPLAY_NOT_RETENTION","baseline_sha256":BASELINE_SHA,"rounds":rounds,"verified_witnesses":verified,"post_replay":post_replay,"planned_rows":planned_rows,"selected_support":[[list(k),list(ij)] for k,ij in support],"completed_insertion":len(extra)-359 if completed==5460 else 0,"witness_rank_verified":len(verified)==6 and len(post_replay)==6,"extra_sources":[[list(k),list(ij)] for k,ij in extra],"checks_from_last_completed_round":True,"completed_rows":completed,"expected_rows":5460,"stop":stop,"telemetry":[e.telemetry() for e in engines],"ready":ready,"remaining":[[list(k),v] for k,v in sorted(remaining.items())] if remaining is not None else None,"final_checks":checks,"sources":saved["sources"],"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())],"integrated_rule_count":139,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_WITNESS_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"rows":completed,"stop":stop,"ready":ready,"residuals":len(remaining) if remaining is not None else None,"telemetry":payload["telemetry"],"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        ap=argparse.ArgumentParser();ap.add_argument("--seconds",type=int,default=1200);args=ap.parse_args()
        b.v.require(300<=args.seconds<=3600,"Arguments")
        run(args)
if __name__=="__main__":main()
