"""Replay the 5460 pinned joint IBP sources with the expanded exact inventory."""
import collections,functools,json,time
from examples import three_loop_stage5_vp05_202203_parent_affine as prior
s=prior.s;b=s.b;m=s.m;p=s.p;sp=s.sp;cov=s.cov;joint=s.joint
ROOT=prior.ROOT.parent/"vp05_stage5_202203_joint_replay"
SOURCE=prior.ROOT/"report_1796816194363796400.json"
SHA="75ca481ec795362dfaa36de71e962c7f04fd0b3e4e7c3f369824ee78c15dca7f"
class Cap(RuntimeError):pass
class Engine(p.Echelon):
    def __init__(self,*args):
        super().__init__(*args);self.max_fill=0
    def telemetry(self):
        return {"ops":self.ops,"terms":self.terms,"rank":len(self.piv),"max_fill":self.max_fill,"candidate_relations":self.candidate_relations}
    def guard(self,row):
        self.max_fill=max(self.max_fill,len(row))
        exceeded=[k for k,v,limit in (("ops",self.ops,p.MAX_OPS),("terms",self.terms,p.MAX_TERMS),("fill",len(row),p.MAX_FILL)) if v>limit]
        if exceeded:raise Cap(",".join(exceeded))
        super().guard(row)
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
def run():
    start=time.monotonic();deadline=start+510
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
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
    completed=0;stop=None;checks=None
    try:
        for k,ij in sources:
            if time.monotonic()>=deadline:raise TimeoutError("Replay budget")
            row=substitute(p.q.exact_row(k,kernel[ij],*ij))
            for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(row,pt))
            completed+=1
            if completed%500==0:print("VP05_JOINT_REPLAY_PROGRESS",json.dumps({"rows":completed,"telemetry":[e.telemetry() for e in engines]}),flush=True)
        checks=[evaluate(e,targets,reduce,pt,candidates) for e,pt in zip(engines,p.old.POINTS)]
    except Cap as exc:stop="modular_cap:"+str(exc)
    except TimeoutError:stop="time_budget"
    remaining=joint.count_residuals(checks,candidates) if checks is not None else None
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)] if checks is not None else None
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_JOINT_REPLAY_NOT_RETENTION","completed_rows":completed,"expected_rows":5460,"stop":stop,"telemetry":[e.telemetry() for e in engines],"ready":ready,"remaining":[[list(k),v] for k,v in sorted(remaining.items())] if remaining is not None else None,"final_checks":checks,"sources":saved["sources"],"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())],"integrated_rule_count":139,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_JOINT_REPLAY_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"rows":completed,"stop":stop,"ready":ready,"residuals":len(remaining) if remaining is not None else None,"telemetry":payload["telemetry"],"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
