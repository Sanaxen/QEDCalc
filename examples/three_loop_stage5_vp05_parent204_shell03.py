"""Reuse pinned shell02 rows, extend analytic substitution to 76/140.
Two field points are diagnostics, not generic rational closure.
"""
import argparse, collections, functools, json, shutil, time
from examples import three_loop_stage5_vp05_parent204_shell as s
from examples import three_loop_vp05_common_residual as prior
f,p,a,old,sp,gap,q=s.f,s.p,s.a,s.old,s.sp,s.gap,s.q
c,r,v=s.c,s.r,s.v
SOURCE=s.ROOT/"report_1796690381953239400.json"
SHA="f451186a9f4c5df76df68addcd38969864b0c07770d1fbf28866ebca55245824"
ROOT=s.c.ROOT/"output"/"vp05_stage5_parent204_shell03"

def checked_decode(items,allow_zero=False):
    row=p.decode(items)
    v.require(len(row)==len(items) and all(len(k)==12 and all(type(x)==int for x in k) for k in row),"Invalid row keys")
    v.require(allow_zero or all(x!=0 for x in row.values()),"Explicit zero")
    return row

def replay_saved(rec,candidates):
    raw=checked_decode(rec["raw"])
    values=checked_decode(rec["analytic"],True)
    out,used,blocked=s.sub(raw,dict.fromkeys(f.SECTORS),lambda k:values[k],candidates)
    v.require(p.encode(out)==rec["substituted"] and p.encode(used)==rec["analytic"] and [list(k) for k in sorted(blocked)]==rec["blocked"],"Saved substitution mismatch")
    return out

def run(hours):
    start=time.monotonic();deadline=start+hours*3600
    def log(tag,**data):
        print(tag,json.dumps({"elapsed_s":round(time.monotonic()-start,2),"free_bytes":shutil.disk_usage(c.ROOT/"output").free,**data}),flush=True)
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Shell03 budget")
        if shutil.disk_usage(c.ROOT/"output").free<r.FLOOR:raise RuntimeError("Disk reserve")
        f.e.b.a.memory()
    log("VP05_SHELL03_PREFLIGHT_BEGIN")
    v.require(v.digest(SOURCE)==SHA,"Shell02 report SHA")
    data=v.load(SOURCE);pins=dict(data["evidence"]);pins[str(SOURCE)]=SHA
    r.check_pins(pins)
    v.require(data["status"]=="VP05_PARENT204_SHELL_PILOT_NOT_CLOSURE" and data["full_closure_proven"] is False and len(data["evidence"])==844,"Shell02 scope")
    scope=data["scope"];targets=s.pilot_targets();seeds=s.schedule(targets)
    v.require(scope["version"]==2 and scope["kernel"]==f.e.b.c.PIN and scope["parent_sha256"]==s.SHA and scope["targets"]==[list(k) for k in targets] and scope["seeds"]==[list(k) for k in seeds] and data["completed_seeds"]==105,"Seed scope")
    checks=data["analytic_ibp_checks"]
    v.require(len(checks)==405 and all(x["residual"]=="0" and not x["unknown"] for x in checks),"Prior checks")
    v.require(collections.Counter(x["sector"] for x in checks)=={69:135,196:135,200:135},"Check sectors")
    prepath=c.AUDIT_DIR/s.stop.s.l.REPORT
    v.require(v.digest(prepath)==s.stop.s.l.SHA,"Preflight SHA")
    pre=v.load(prepath)
    v.require(v.digest(c.DEFERRED_PATH)==pre["ledger_sha256"],"Ledger")
    candidates={gap.indices(x) for x in pre["candidate_masters"]}
    v.require(len(candidates)==63 and None not in candidates and f.a.CAND in candidates and not set(targets)&candidates,"Candidate scope")
    v.require(v.digest(prior.SOURCE)==prior.SHA,"Common summary SHA")
    common=v.load(prior.SOURCE);ext=s.common.ROOT/"extension.json"
    v.require(v.digest(ext)==common["extension_sha256"],"Extension SHA")
    pins.update({str(prior.SOURCE):prior.SHA,str(ext):common["extension_sha256"],str(prepath):s.stop.s.l.SHA,str(c.DEFERRED_PATH):pre["ledger_sha256"]})
    spec=old.build_family_spec("VP05_full");kernel=old.build_kernel(spec.propagators)
    v.require(old.digest(kernel)==f.e.b.c.PIN,"Kernel")
    reducers={sec:s.Extended(spec.propagators,sec,deadline) for sec in s.common.NEW}
    @functools.lru_cache(maxsize=4096)
    def reduce(k):
        guard();red=reducers[gap.sector(k)];a.begin_seed(red);return red.reduce(k)
    # Replay prior low-degree analytic extension with the new engine.
    verified=s.common.validate_extension(reducers,spec.propagators,kernel,reduce,deadline)
    v.require(verified==v.load(ext)["results"],"Extension replay")
    log("VP05_SHELL03_EXTENSION_PASS",rows=sum(len(x["rows"]) for x in verified))
    ROOT.mkdir(exist_ok=True)
    rows=[];baseline=[];counts=collections.Counter();newkeys=set();blockedkeys=set()
    operators=sorted(kernel)
    for i,ex in enumerate(seeds):
        guard();src=s.ROOT/f"seed{i:04d}.json"
        v.require(str(src) in pins and v.digest(src)==pins[str(src)],"Seed SHA")
        saved=v.load(src)
        v.require(saved["scope"]==scope and saved["seed"]==list(ex) and len(saved["rows"])==15,"Seed identity")
        records=[]
        for rec,ij in zip(saved["rows"],operators):
            guard();v.require(rec["operator"]==list(ij),"Operator")
            base=replay_saved(rec,candidates)
            # Keep scope of old extension (s<=6,dots<=4); no silent degree7 expansion.
            allowed={k:x for k,x in base.items() if k not in candidates and gap.sector(k) in reducers and a.degrees(k)[0]>6}
            active={k:x for k,x in base.items() if k not in allowed}
            sub,used,blocked=s.sub(active,reducers,reduce,candidates)
            sub.update(allowed);blocked.update({k:a.degrees(k) for k in allowed})
            newkeys.update(used);blockedkeys.update(blocked)
            counts.update(raw_terms=len(rec["raw"]),baseline_terms=len(base),extended_terms=len(sub),blocked_rows=bool(blocked))
            baseline.append(base);rows.append(sub)
            records.append({"operator":list(ij),"substituted":p.encode(sub),"analytic":p.encode(used),"blocked":[list(k) for k in sorted(blocked)]})
        dest=ROOT/f"seed{i:04d}.json"
        payload={"source_sha256":pins[str(src)],"extension_sha256":pins[str(ext)],"seed":list(ex),"rows":records}
        pins[str(dest)]=s.common.save(dest,payload)
        log("VP05_SHELL03_SEED",done=i+1,total=len(seeds),counts=dict(counts))
    v.require(len(rows)==1575 and counts["raw_terms"]==18241 and counts["baseline_terms"]==17219,"Row inventory")
    trials=[]
    for pt,prev in zip(old.POINTS,data["trials"]):
        guard()
        v.require(prev["point"]==list(pt),"Point")
        original=s.exact.Trace(pt[0],candidates,deadline)
        eng=s.exact.Trace(pt[0],candidates,deadline)
        for i,(x,y) in enumerate(zip(baseline,rows)):
            guard();original.insert_source(p.field_row(x,pt),i);eng.insert_source(p.field_row(y,pt),i)
            if (i+1)%100==0:log("VP05_SHELL03_MODULAR",point=list(pt),done=i+1,total=len(rows))
        v.require([original.target(k) for k in targets]==prev["targets"] and len(original.piv)==prev["rank"] and original.candidate_relations==prev["candidate_relations"],"Baseline replay")
        result=[eng.target(k) for k in targets]
        residual=collections.Counter(gap.sector(tuple(k)) for t in result for k,x in t["remainder"] if tuple(k) not in candidates)
        trials.append({"point":list(pt),"rank":len(eng.piv),"candidate_relations":eng.candidate_relations,"targets":result,"residual_sectors":dict(sorted(residual.items())),"operations":eng.ops,"terms":eng.terms})
        log("VP05_SHELL03_POINT",point=list(pt),ready=sum(t["candidate_only"] for t in result),residual=dict(residual))
    r.check_pins(pins)
    payload={"status":"VP05_PARENT204_SHELL03_NOT_CLOSURE","source_sha256":SHA,"counts":dict(counts),"analytic_keys":[list(k) for k in sorted(newkeys)],"blocked_keys":[list(k) for k in sorted(blockedkeys)],"trials":trials,"evidence":pins,"full_closure_proven":False}
    dest=ROOT/f"report_{time.time_ns()}.json"
    with dest.open("x",encoding="utf-8") as out:json.dump(payload,out,indent=2)
    log(payload["status"],counts=dict(counts),ready=[sum(t["candidate_only"] for t in x["targets"]) for x in trials],report=str(dest))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=2:ap.error("Budget <=2 hours")
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={s.stop.F},"Registry scope")
        run(args.hours)
if __name__=="__main__":main()
