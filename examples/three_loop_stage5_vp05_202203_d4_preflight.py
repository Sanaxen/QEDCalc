"""Read-only exact raw reachability of the two pinned d4 nuisance columns."""
import collections
import json
import time
from examples import three_loop_stage5_vp05_202203_dot_preflight as d
sh=d.sh
FOCUS=sh.ROOT.parent/"vp05_stage5_202203_dot_focus"/"report_1796884660528663400.json"
SHA="10c9c74058a2ffbf332d5318ab533c5e35ac0128709997e0327bdb5d8378647a"
ROOT=sh.ROOT.parent/"vp05_stage5_202203_d4_preflight"
TARGETS={(1,1,0,1,-1,0,3,3,0,0,-1,0),(1,1,0,1,-1,0,4,2,0,0,-1,0)}
BASE=(8,6,3)
BOUNDS=(9,6,4)
def inspect(kernel,seen,guard):
    refs=collections.defaultdict(set);counts=collections.Counter()
    for target in sorted(TARGETS):
        guard()
        for k,ijs in sh.inverse.inverse_seeds(target,kernel).items():
            for ij in ijs:
                counts["occurrences"]+=1
                if sh.cov.sector(k)!=203:reason="sector"
                elif not sh.p.q.scope(k,*BOUNDS):reason="outside"
                elif (k,ij) in seen:reason="seen"
                else:
                    refs[k,ij].add(target);reason="eligible"
                counts[reason]+=1
    verified=[];old=[];checked=0
    for k,ij in sorted(refs):
        guard()
        raw=sh.p.q.exact_row(k,kernel[ij],*ij);checked+=1
        hits=set(raw)&refs[k,ij]
        common=hits&set.intersection(*(set(sh.p.field_row(raw,pt)) for pt in sh.p.old.POINTS))
        if not common:
            counts["no_common_hit"]+=1;continue
        item={"seed":list(k),"operator":list(ij),"degrees":list(d.degrees(k)),"raw":sh.p.encode(raw),"common_hits":[list(x) for x in sorted(common)],"raw_terms":len(raw),"outside_base_terms":sum(not sh.p.q.scope(x,*BASE) for x in raw),"outside_expanded_terms":sum(not sh.p.q.scope(x,*BOUNDS) for x in raw)}
        (old if sh.p.q.scope(k,*BASE) else verified).append(item)
    def score(x):
        return (-len(x["common_hits"]),x["outside_expanded_terms"],x["outside_base_terms"],x["raw_terms"],x["seed"],x["operator"])
    verified.sort(key=score);old.sort(key=score)
    return {"counts":dict(counts),"unique_refs":len(refs),"exact_checked":checked,"new_shell_verified":verified,"old_scope_verified":old,"new_shell_target_coverage":[list(k) for k in sorted({tuple(k) for x in verified for k in x["common_hits"]})],"search_ready":bool(verified)}
def run():
    start=time.monotonic()
    def guard():
        if time.monotonic()-start>=240:raise TimeoutError("d4 preflight budget")
        sh.check_host()
    guard()
    pins={str(FOCUS):SHA};sh.b.r.check_pins(pins)
    f=sh.b.v.load(FOCUS)
    sh.b.v.require(f["status"]=="VP05_STAGE5_DOT_FOCUS_NOT_RETENTION" and f["stop"]=="focus_candidates_exhausted" and f["paired_prefix"]==7867 and f["attempted_ref"] is None and len(f["screen_records"])==45 and len(f["insertion_records"])==1,"Focus scope")
    sh.b.v.require(f["focus_record"]["same_nuisance"] and all({tuple(k) for k in lane}==TARGETS for lane in f["focus_record"]["nuisance"]),"Target scope")
    pins.update(f["evidence"]);pins[str(FOCUS)]=SHA;sh.b.r.check_pins(pins)
    seen={(tuple(x["seed"]),tuple(x["operator"])) for x in f["sources"]}
    seen.update((tuple(k),tuple(ij)) for field in ("extra_sources","unfinished_pool") for k,ij in f[field])
    sh.b.v.require(len(seen)==13788,"Source union")
    kernel=sh.m.old.build_kernel(sh.m.old.build_family_spec("VP05_full").propagators)
    sh.b.v.require(sh.m.old.digest(kernel)==sh.b.f.e.b.c.PIN,"Kernel pin")
    result=inspect(kernel,seen,guard)
    result["previous_screen_overlap"]=sum((tuple(x["seed"]),tuple(x["operator"])) in {(tuple(y["seed"]),tuple(y["operator"])) for y in f["screen_records"]} for x in result["old_scope_verified"])
    result["joint_candidates"]=[x for x in f["screen_records"] if max(x["fresh"])<=5 and all(x["linked"])]
    sh.b.r.check_pins(pins)
    ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    payload={"status":"VP05_D4_PREFLIGHT_NOT_RETENTION","targets":[list(k) for k in sorted(TARGETS)],"result":result,"replay_executed":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    sh.cov.save_report(path,payload)
    print("VP05_D4_PREFLIGHT_SUMMARY",json.dumps({"checked":result["exact_checked"],"new_shell_verified":len(result["new_shell_verified"]),"old_scope_verified":len(result["old_scope_verified"]),"coverage":result["new_shell_target_coverage"],"joint_candidates":len(result["joint_candidates"]),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
    print("VP05_D4_PREFLIGHT_REPORT",str(path),flush=True)
    print(payload["status"],flush=True)
def main():
    with sh.b.c._controller_lock():
        sh.b.c._cache_registry_once()
        sh.b.v.require(set(sh.b.c.execution_families())==set(sh.b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
