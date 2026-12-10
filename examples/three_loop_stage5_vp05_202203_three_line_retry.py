"""Read-only analytic screening of the 51 newly introduced three-line integrals."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_lower_integration as i
j=i.j;f=i.f;sp=i.sp
ROOT=i.ROOT.parent/"vp05_stage5_202203_three_line_retry"
SOURCE=i.ROOT/"report_1796939116034703400.json"
SHA="3cd8a7d828703909d24f10c3d3c9febc99c7448a72d51bea720a919a26cee176"
SECTORS={137:16,193:11,131:10,194:6,73:4,200:3,138:1}
def mass_match(masses,active,master):
    return len(active)==3 and [x for x in master if x>0]==[1,1,1] and all(masses[h]=="m2" for h in active) and all(masses[h]=="m2" for h,v in enumerate(master) if v>0)
def run():
    start=time.monotonic();deadline=start+240
    def guard():
        j.check_host()
        if time.monotonic()>=deadline:raise TimeoutError("three line budget")
    guard();j.b.r.check_pins({str(SOURCE):SHA})
    src=j.b.v.load(SOURCE)
    j.b.v.require(src["status"]=="VP05_STAGE5_LOWER_INTEGRATION_NOT_RETENTION" and len(src["audit"])==53 and all(x["exact_replay"] for x in src["audit"]) and not src["matrix_mutated"],"Integration scope")
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;j.b.r.check_pins(pins)
    j.b.v.require(pins.get(str(f.SOURCE))==f.SHA and pins.get(str(j.SOURCE))==j.SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA and pins.get(str(i.CERT))==i.SHA,"Evidence chain")
    focus=src["focus"]
    sets=[{tuple(k) for k in m["introduced"]} for x in focus for m in x["metrics"]]
    j.b.v.require(len(focus)==2 and len(sets)==4 and all(s==sets[0] for s in sets) and dict(collections.Counter(f.sector(k) for k in sets[0]))==SECTORS,"Introduced scope")
    targets=sets[0]
    boundary=j.b.v.load(j.s.lower.SOURCE);prior=j.b.v.load(j.SOURCE);adaptive=j.b.v.load(f.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    old={tuple(k):j.s.lower.decode(v) for k,v in prior["integrated_rules"]}
    new={tuple(k):j.s.lower.decode(v) for k,v in src["rules"]}
    dynamic={tuple(k):j.s.lower.decode(v) for k,v in adaptive["dynamic_rules"]}
    residuals={tuple(k) for k,v in adaptive["remaining"]}
    j.b.v.require(len(masters)==63 and len(old)==139 and len(new)==53 and len(residuals)==22 and not targets&(masters|residuals|set(new)),"Protected scope")
    props=j.m.old.build_family_spec("VP05_full").propagators
    kernel=j.m.old.build_kernel(props)
    j.b.v.require(j.m.old.digest(kernel)==j.b.f.e.b.c.PIN,"Kernel pin")
    loops=j.m.old.MOM[:3];mom=[j.b.f.a.momentum(x) for x in props]
    matrix=sp.Matrix([[v.coeff(x) for x in loops] for v in mom])
    masses=[x.mass for x in props]
    rules={};lanes=[]
    for sec,n in sorted(SECTORS.items()):
        guard();active=[h for h in range(12) if sec&(1<<h)]
        local=matrix[active,:];rank=local.rank();det=local.det()
        tag=j.joint.classify(matrix,masses,sec)
        rd=None;records=[]
        for k in sorted(t for t in targets if f.sector(t)==sec):
            guard();out=None;kind="unresolved"
            if k in old:out=old[k];kind="existing_rule"
            elif rank<3:
                out={};kind="scaleless_free_loop"
            elif abs(det)==1 and any(masses[h]=="0" for h in active):
                out={};kind="scaleless_massless_factor"
            elif tag=="factorized" and abs(det)==1 and mass_match(masses,active,j.m.MASTER) and f.degree(k)[1]<=j.b.f.MAX_DEGREE and f.degree(k)[2]<=j.b.f.MAX_DOTS and j.m.MASTER in masters:
                if rd is None:
                    rd=j.b.f.Reducer(props,sec,deadline);j.b.a.begin_seed(rd)
                    j.b.v.require(rd.reduce(j.b.f.scalar(sec))==1,"Scalar normalization")
                j.b.a.begin_seed(rd);v=sp.cancel(rd.reduce(k));out={j.m.MASTER:v} if v else {};kind="factorized"
            if out is not None:
                j.b.v.require(set(out)<=masters,"Candidate-only analytic rule")
                if k in dynamic:j.b.v.require(out==dynamic[k],"Prior dynamic rule mismatch")
                rules[k]=out
            records.append({"key":list(k),"degree":list(f.degree(k)),"kind":kind,"rule":j.p.encode(out) if out is not None else None,"prior_dynamic_match":k in dynamic and out==dynamic[k]})
        lane={"sector":sec,"active_lines":[h+1 for h in active],"momenta":[str(mom[h]) for h in active],"masses":[str(masses[h]) for h in active],"rank":rank,"determinant":str(det),"geometry":tag,"records":records,"classification":dict(collections.Counter(x["kind"] for x in records))}
        lanes.append(lane);print("VP05_THREE_LINE_LANE",json.dumps({k:v for k,v in lane.items() if k!="records"}),flush=True)
    j.b.v.require(sum(x["kind"]=="scaleless_free_loop" for lane in lanes for x in lane["records"])==11 and all(not rules[k] for k in rules if f.sector(k)==193),"Preserve zero scope")
    protected=masters|residuals;result=[]
    for x in focus:
        pair=[];metrics=[]
        for pt,encoded in zip(j.p.old.POINTS,x["normal"]):
            guard();before={tuple(k):v for k,v in encoded}
            j.b.v.require(len(set(before)-protected)==1559 and targets<=set(before),"Focus scope")
            after=i.apply(before,{k:j.p.field_row(v,pt) for k,v in rules.items()},pt[0])
            j.b.v.require(not set(after)&set(rules),"Substitution completeness")
            metrics.append(i.metrics(before,after,protected,set(rules)));pair.append(after)
        result.append({"target":x["target"],"metrics":metrics,"normal":[i.a.enc(n) for n in pair],"same_support":set(pair[0])==set(pair[1])})
        print("VP05_THREE_LINE_FOCUS",json.dumps({"target":x["target"],"after":[m["after"] for m in metrics],"same_support":result[-1]["same_support"]}),flush=True)
    guard();j.b.r.check_pins(pins)
    ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_THREE_LINE_NOT_RETENTION","lanes":lanes,"rules":[[list(k),j.p.encode(v)] for k,v in sorted(rules.items())],"unresolved":[list(k) for k in sorted(targets-set(rules))],"focus":result,"matrix_mutated":False,"residual_rank_recomputed":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_THREE_LINE_REPORT",str(path),flush=True)
    print("VP05_STAGE5_THREE_LINE_NOT_RETENTION",json.dumps({"resolved":len(rules),"unresolved":51-len(rules),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with j.b.c._controller_lock():
        j.b.c._cache_registry_once()
        j.b.v.require(set(j.b.c.execution_families())==set(j.b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
