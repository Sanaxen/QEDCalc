"""Read-only lower-sector inventory from pinned adaptive result."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_adaptive_joint as j
ROOT=j.ROOT.parent/"vp05_stage5_202203_lower_frontier"
SOURCE=j.ROOT/"report_1796895952033096300.json"
SHA="598804b4314b4ee3038dcb770c8f41fa21f201ca83cabf4339997007833619b1"
SECTORS={75:1,139:55,195:174,201:163}
def degree(k):
    return (sum(max(x,0) for x in k),sum(max(-x,0) for x in k),sum(max(x-1,0) for x in k))
def sector(k):
    return sum(1<<i for i,x in enumerate(k) if x>0)
def inventory(targets,kernel,seen,guard):
    refs=collections.defaultdict(set)
    for k in sorted(targets):
        guard()
        for seed,ijs in j.inverse.inverse_seeds(k,kernel).items():
            if sector(seed)!=sector(k) or not j.p.q.scope(seed,9,7,4):continue
            for ij in ijs:
                if (seed,ij) not in seen:refs[seed,ij].add(k)
    ordered=sorted(refs,key=lambda ref:(-len(refs[ref]),degree(ref[0]),ref))
    verified=[];covered=set()
    for seed,ij in ordered[:512]:
        guard()
        raw=j.p.q.exact_row(seed,kernel[ij],*ij)
        hits=set(raw)&refs[seed,ij]&set.intersection(*(set(j.p.field_row(raw,pt)) for pt in j.p.old.POINTS))
        if hits:
            covered.update(hits)
            verified.append({"seed":list(seed),"operator":list(ij),"raw":j.p.encode(raw),"hits":[list(k) for k in sorted(hits)],"raw_terms":len(raw),"outside_sector_terms":sum(sector(k)!=sector(seed) for k in raw)})
    return {"inverse_refs":len(ordered),"checked":min(512,len(ordered)),"verified":verified,"covered":[list(k) for k in sorted(covered)],"uncovered":[list(k) for k in sorted(set(targets)-covered)]}
def run():
    start=time.monotonic()
    def guard():
        j.check_host()
        if time.monotonic()-start>=240:raise TimeoutError("lower inventory budget")
    guard()
    pins={str(SOURCE):SHA};j.b.r.check_pins(pins)
    src=j.b.v.load(SOURCE)
    j.b.v.require(src["status"]=="VP05_STAGE5_ADAPTIVE_JOINT_NOT_RETENTION" and src["stop"]=="adaptive_candidates_exhausted" and src["paired_prefix"]==8580 and src["attempted_ref"] is None and src["auxiliary_stats_committed"] and len(src["screen_records"])==509,"Adaptive scope")
    pins.update(src["evidence"]);pins[str(SOURCE)]=SHA;j.b.r.check_pins(pins)
    records=list(src["focus_record"].values())
    j.b.v.require(len(records)==2 and all(x["same_support"] and x["free_counts"]==[1567,1567] for x in records),"Focus scope")
    sets=[{tuple(k) for k in x["common_free"]} for x in records]
    j.b.v.require(sets[0]==sets[1] and len(sets[0])==1567,"Common free scope")
    targets={k for k in sets[0] if sector(k) in SECTORS}
    j.b.v.require(dict(collections.Counter(sector(k) for k in targets))==SECTORS,"Lower sector scope")
    boundary=j.b.v.load(j.s.lower.SOURCE)
    j.b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Boundary pin")
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    report=j.b.v.load(j.SOURCE)
    j.b.v.require(pins.get(str(j.SOURCE))==j.SHA,"Rule pin")
    rules={tuple(k):j.s.lower.decode(v) for k,v in report["integrated_rules"]}
    j.b.v.require(len(candidates)==63 and len(rules)==139,"Rule scope")
    props=j.m.old.build_family_spec("VP05_full").propagators
    kernel=j.m.old.build_kernel(props)
    j.b.v.require(j.m.old.digest(kernel)==j.b.f.e.b.c.PIN,"Kernel pin")
    momenta=[j.b.f.a.momentum(x) for x in props]
    matrix=j.sp.Matrix([[v.coeff(x) for x in j.m.old.MOM[:3]] for v in momenta])
    masses=[x.mass for x in props]
    seen={(tuple(x["seed"]),tuple(x["operator"])) for x in src["sources"]}
    seen.update((tuple(k),tuple(ij)) for name in ("extra_sources","unfinished_pool") for k,ij in src[name])
    j.b.v.require(len(seen)==5460+461+8580,"Committed refs")
    lanes=[]
    for sec in sorted(SECTORS):
        guard()
        keys=sorted(k for k in targets if sector(k)==sec)
        tag=j.joint.classify(matrix,masses,sec)
        active=[i for i in range(12) if sec&(1<<i)]
        local=matrix[active,:]
        rd=None;rows=[];unknown=[]
        for k in keys:
            guard()
            if k in rules:kind="existing_rule";out=rules[k]
            elif k in candidates:kind="protected_candidate";out={k:j.sp.S.One}
            elif tag=="zero":kind="analytic_zero";out={}
            elif tag=="factorized" and local.shape==(3,3) and abs(local.det())==1 and degree(k)[1]<=j.b.f.MAX_DEGREE and degree(k)[2]<=j.b.f.MAX_DOTS:
                if rd is None:
                    rd=j.b.f.Reducer(props,sec,start+240);j.b.a.begin_seed(rd)
                    j.b.v.require(rd.reduce(j.b.f.scalar(sec))==1,"Scalar normalization")
                j.b.a.begin_seed(rd);v=j.sp.cancel(rd.reduce(k));out={j.m.MASTER:v} if v else {};kind="factorized"
            else:kind="unresolved";out={};unknown.append(k)
            rows.append({"key":list(k),"degree":list(degree(k)),"kind":kind,"rule":j.p.encode(out) if kind!="unresolved" else None,"candidate_only":kind!="unresolved" and set(out)<=candidates})
        inv=inventory(unknown,kernel,seen,guard)
        lane={"sector":sec,"geometry":tag,"active_lines":active,"momentum_rank":local.rank(),"targets":rows,"classification":dict(collections.Counter(x["kind"] for x in rows)),"local_ibp":inv}
        lanes.append(lane)
        print("VP05_LOWER_FRONTIER_LANE",json.dumps({"sector":sec,"geometry":tag,"classification":lane["classification"],"inverse_refs":inv["inverse_refs"],"checked":inv["checked"],"verified":len(inv["verified"]),"covered":len(inv["covered"])}),flush=True)
    j.b.r.check_pins(pins);guard()
    ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    payload={"status":"VP05_STAGE5_LOWER_FRONTIER_NOT_RETENTION","lanes":lanes,"source_replay_executed":False,"matrix_mutated":False,"symmetry_checked":False,"local_rank_checked":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    j.cov.save_report(path,payload)
    print("VP05_LOWER_FRONTIER_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with j.b.c._controller_lock():
        j.b.c._cache_registry_once()
        j.b.v.require(set(j.b.c.execution_families())==set(j.b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
