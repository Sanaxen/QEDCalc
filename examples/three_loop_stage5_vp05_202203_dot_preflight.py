"""Read-only shell reachability preflight; no echelon replay or promotion."""
import collections
import json
import math
import time
from examples import three_loop_stage5_vp05_202203_shell as sh

SOURCE=sh.ROOT/"report_1796878117006650100.json"
SHA="5d64d7ab55a5dcce071864728e5bbbb9ac478f33c35b8115c534318ab9dd23c6"
ROOT=sh.ROOT.parent/"vp05_stage5_202203_dot_preflight"
BOUNDS={"d":(8,6,3)}
PRIOR=sh.ROOT.parent/"vp05_stage5_202203_shell_preflight"/"report_1796879917593784400.json"
BASE=(8,6,2)
MAX_EXACT=256

def degrees(k):
    return (sum(max(x,0) for x in k),sum(max(-x,0) for x in k),sum(max(x-1,0) for x in k))

def envelope_count(sec,bounds):
    r,s,d=bounds
    n=sec.bit_count()
    return math.comb(n+min(d,r-n),n)*math.comb(12-n+s,12-n) if r>=n else 0

def inspect_lane(frontier,residuals,seen,sec,axis,kernel,guard):
    scope=sh.p.q.scope
    bounds=BOUNDS[axis]
    targets={k for k in frontier.keys()|residuals.keys() if sh.cov.sector(k)==sec}
    counts=collections.Counter()
    refs=collections.defaultdict(set)
    for target in sorted(targets):
        guard()
        for k,ijs in sh.inverse.inverse_seeds(target,kernel).items():
            for ij in ijs:
                counts["inverse_occurrences"]+=1
                if sh.cov.sector(k)!=sec: reason="sector"
                elif not scope(k,*bounds):
                    r,s,d=degrees(k)
                    reason="outside_"+",".join(x for x,v,m in zip("rsd",(r,s,d),bounds) if v>m)
                elif scope(k,*BASE):reason="base_scope"
                elif (k,ij) in seen:reason="seen"
                else:
                    refs[k,ij].add(target);reason="eligible"
                counts[reason]+=1
    ordered=sorted(refs,key=lambda ref:(-sum(residuals.get(t,0) for t in refs[ref]),-sum(frontier.get(t,0) for t in refs[ref]),sum(abs(x) for x in ref[0]),ref))
    verified=[]
    for k,ij in ordered[:MAX_EXACT]:
        guard()
        raw=sh.p.q.exact_row(k,kernel[ij],*ij)
        hits=set(raw)&refs[k,ij]
        if hits:
            field_hits=[set(sh.p.field_row(raw,pt))&hits for pt in sh.p.old.POINTS]
            common=set.intersection(*field_hits)
            if not common:
                counts["no_common_modular_hit"]+=1
                continue
            verified.append({"seed":list(k),"operator":list(ij),"hits":[list(x) for x in sorted(hits)],"raw":sh.p.encode(raw),"common_hits":[list(x) for x in sorted(common)],"residual_hits":[list(x) for x in sorted(common&residuals.keys())]})
        else:counts["exact_cancelled"]+=1
    legal=envelope_count(sec,bounds)-envelope_count(sec,BASE)
    # Independent direct enumeration, even when inverse reachability is empty.
    samples=[]
    if legal:
        for k in sh.p.q.boundary_seeds(sec,*bounds):
            guard()
            if scope(k,*BASE):continue
            if not scope(k,*bounds) or sh.cov.sector(k)!=sec:raise ValueError("Enumeration scope")
            for ij in sorted(kernel):
                if (k,ij) in seen:continue
                raw=sh.p.q.exact_row(k,kernel[ij],*ij)
                if raw:
                    samples.append({"seed":list(k),"operator":list(ij),"raw":sh.p.encode(raw),
                                    "linked": [list(x) for x in sorted(set(raw)&targets)]})
                    break
            if len(samples)>=3:break
    return {"sector":sec,"axis":axis,"legal_seed_count":legal,"frontier_count":len(targets),
            "degree_histogram":[[list(k),v] for k,v in sorted(collections.Counter(degrees(k) for k in targets).items())],
            "rejections":dict(counts),"unique_inverse_refs":len(refs),"exact_checked":min(len(refs),MAX_EXACT),
            "verified":verified,"direct_samples":samples,"residual_linked_refs":sum(bool(x["residual_hits"]) for x in verified),"search_ready":bool(verified)}

def run():
    start=time.monotonic()
    def guard():
        if time.monotonic()-start>=240:raise TimeoutError("Preflight budget")
        sh.check_host()
    guard()
    pins={str(SOURCE):SHA,str(PRIOR):"c3f9c7cc804d708e17c1808168b4abdfc389308c4415be40091e5358d404b22e"}
    sh.b.r.check_pins(pins)
    prior=sh.b.v.load(PRIOR)
    sh.b.v.require(prior["status"]=="VP05_SHELL_PREFLIGHT_NOT_RETENTION" and prior["search_ready"] is False and prior["evidence"][str(SOURCE)]==SHA,"Prior preflight scope")
    report=sh.b.v.load(SOURCE)
    sh.b.v.require(report["status"]=="VP05_STAGE5_SHELL_NOT_RETENTION" and report["paired_prefix"]==7866 and report["attempted_ref"] is None and len(report["sweeps"])==20 and all(x["proposals"]==0 for x in report["sweeps"]),"Shell scope")
    pins.update(report["evidence"]);pins[str(SOURCE)]=SHA
    sh.b.r.check_pins(pins)
    frontier={tuple(k):v for k,v in report["frontier"]}
    residuals={tuple(k):v for k,v in report["remaining"]}
    sh.b.v.require(len(residuals)==22,"Residual scope")
    seen={(tuple(x["seed"]),tuple(x["operator"])) for x in report["sources"]}
    seen.update((tuple(k),tuple(ij)) for field in ("extra_sources","unfinished_pool") for k,ij in report[field])
    sh.b.v.require(len(seen)==13787,"Source union")
    kernel=sh.m.old.build_kernel(sh.m.old.build_family_spec("VP05_full").propagators)
    sh.b.v.require(sh.m.old.digest(kernel)==sh.b.f.e.b.c.PIN,"Kernel pin")
    lanes=[]
    for sec in (202,203):
        for axis in ("d",):
            lane=inspect_lane(frontier,residuals,seen,sec,axis,kernel,guard)
            lanes.append(lane)
            print("VP05_DOT_PREFLIGHT_LANE",json.dumps({k:v for k,v in lane.items() if k not in ("verified","direct_samples","degree_histogram")}),flush=True)
    sh.b.r.check_pins(pins)
    ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    payload={"status":"VP05_DOT_PREFLIGHT_NOT_RETENTION","lanes":lanes,
             "search_ready":any(x["search_ready"] for x in lanes),"replay_executed":False,
             "full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    sh.cov.save_report(path,payload)
    print("VP05_DOT_PREFLIGHT_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"search_ready":payload["search_ready"],"long_search_launched":False,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)

def main():
    with sh.b.c._controller_lock():
        sh.b.c._cache_registry_once()
        sh.b.v.require(set(sh.b.c.execution_families())==set(sh.b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()

if __name__=="__main__":main()
