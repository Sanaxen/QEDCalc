"""Bounded inverse seed continuation from the pinned Shell07 pilot."""
import argparse, collections, functools, json, shutil, time
from examples import three_loop_stage5_vp05_parent204_shell07 as prior
b=prior.b
ROOT=prior.ROOT.parent/"vp05_stage5_parent204_shell08"
CACHE_SHA="a6f84e5690e323a2876a7f3b18692363fdece54fdc85c0cb4f97545fcaf2fb12"
PILOT_SHA="9170dba873fc1ba5814812fcfa4b70b88dfa7698ef96387be28947cc86ea53a0"
MAX_ROUNDS=4
BATCH=8

def propose(count,seen,kernel,dots,limit=BATCH):
    hits=collections.defaultdict(set)
    for k in sorted(count):
        for ex in b.inv.inverse_seeds(k,kernel):
            if ex not in seen and b.eligible(ex) and b.a.degrees(ex) in ((5,dots),(6,dots)):
                hits[ex].add(k)
    return sorted(hits,key=lambda ex:(-sum(count[k] for k in hits[ex]),b.a.degrees(ex),ex))[:limit]

def run(hours,*,on_complete=None):
    start=time.monotonic();deadline=start+hours*3600
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Shell08 budget")
        if shutil.disk_usage(ROOT.parent).free<b.r.FLOOR:raise RuntimeError("Disk reserve")
        b.f.e.b.a.memory()
    def log(tag,**kw):
        print(tag,json.dumps({"elapsed_s":round(time.monotonic()-start,2),"free_bytes":shutil.disk_usage(ROOT.parent).free,"memory":b.process_memory(),**kw}),flush=True)
    cache_path=prior.ROOT/"baseline.json";pilot_path=prior.ROOT/"pilot.json"
    pins={str(prior.REPORT):prior.SHA,str(cache_path):CACHE_SHA,str(pilot_path):PILOT_SHA}
    b.r.check_pins(pins)
    report=b.v.load(prior.REPORT);pilot=b.v.load(pilot_path)
    pins.update(report["evidence"]);b.r.check_pins(pins)
    b.v.require(pilot["status"]=="VP05_SHELL07_PILOT_NOT_CLOSURE" and pilot["baseline_sha256"]==CACHE_SHA and pilot["rows"]==13620 and len(pilot["seeds"])==10 and pilot["full_closure_proven"] is False,"Pilot scope")
    prepath=b.c.AUDIT_DIR/b.s.stop.s.l.REPORT
    b.v.require(b.v.digest(prepath)==b.s.stop.s.l.SHA,"Preflight")
    pre=b.v.load(prepath)
    b.v.require(b.v.digest(b.c.DEFERRED_PATH)==pre["ledger_sha256"],"Ledger")
    pins[str(prepath)]=b.s.stop.s.l.SHA;pins[str(b.c.DEFERRED_PATH)]=pre["ledger_sha256"]
    candidates={b.gap.indices(x) for x in pre["candidate_masters"]}
    b.v.require(len(candidates)==63 and None not in candidates and b.f.a.CAND in candidates,"Candidates")
    cache=b.v.load(cache_path)
    b.v.require(cache["report_sha256"]==prior.SHA and cache["rows"]==13470 and [x["prime"] for x in cache["engines"]]==[pt[0] for pt in b.old.POINTS],"Cache scope")
    engines=[prior.restore(x,candidates,deadline,13470) for x in cache["engines"]]
    seen={tuple(k) for k in cache["seen"]};rows=13470
    del cache
    b.v.require(len(seen)*15==rows,"Seed count")
    targets=b.s.pilot_targets()
    def checks():
        return [{"point":list(pt),"rank":len(e.piv),"candidate_relations":e.candidate_relations,"targets":[e.target(k) for k in targets]} for pt,e in zip(b.old.POINTS,engines)]
    current=checks();b.v.require(current==report["trials"],"Baseline high audit")
    low=[k for d in range(5) for k in b.shell(d,0) if k not in candidates]
    audit=b.v.load(prior.prev.ROOT/"audit_s4d0.json")
    b.v.require([[e.target(k) for k in low] for e in engines]==audit["low_checks"],"Baseline low audit")
    log("VP05_SHELL08_CACHE_PASS",rows=rows)
    spec=b.old.build_family_spec("VP05_full");kernel=b.old.build_kernel(spec.propagators)
    b.v.require(b.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    reducers={sec:b.s.Extended(spec.propagators,sec,deadline) for sec in b.s.common.SECTORS}
    maps=b.v.load(b.a.PILOT)
    b.v.require(b.v.digest(b.a.PILOT)==b.a.SHA and all(reducers[k].map in maps["maps"] for k in b.f.SECTORS),"Prior maps")
    ext=b.s.common.ROOT/"extension.json"
    b.v.require(str(ext) in pins and all(reducers[x["sector"]].map==x["map"] for x in b.v.load(ext)["results"]),"Extension maps")
    @functools.lru_cache(maxsize=4096)
    def reduce(k):
        guard();red=reducers[b.gap.sector(k)];b.a.begin_seed(red);return red.reduce(k)
    def record(ex,ij,values=None):
        guard();raw=b.q.exact_row(ex,kernel[ij],*ij)
        blocked={k:v for k,v in raw.items() if k not in candidates and b.gap.sector(k) in reducers and b.a.degrees(k)[0]>6}
        sub,used,other=b.s.sub({k:v for k,v in raw.items() if k not in blocked},reducers,reduce if values is None else lambda k:values[k],candidates)
        sub.update(blocked)
        return {"operator":list(ij),"raw":b.p.encode(raw),"substituted":b.p.encode(sub),"analytic":b.p.encode(used),"blocked":[list(k) for k in sorted(set(other)|set(blocked))]}
    def insert(ex,records):
        nonlocal rows
        b.v.require(ex not in seen and len(records)==15,"Seed identity")
        for rec,ij in zip(records,sorted(kernel)):
            guard()
            b.v.require(record(ex,ij,b.m.checked_decode(rec["analytic"],True))==rec,"Original IBP/substitution replay")
            sub=b.m.checked_decode(rec["substituted"])
            for e,pt in zip(engines,b.old.POINTS):e.insert_source(b.p.field_row(sub,pt),rows)
            rows+=1
        seen.add(ex)
    for i,key in enumerate(pilot["seeds"]):
        path=prior.ROOT/f"seed{i:03d}.json";pins[str(path)]=b.v.digest(path)
        rec=b.v.load(path)
        b.v.require(rec["baseline_sha256"]==CACHE_SHA and rec["seed"]==key and rec["before"]==current and rec["full_closure_proven"] is False,"Pilot seed scope")
        insert(tuple(key),rec["rows"]);current=checks()
        b.v.require(current==rec["after"],"Pilot seed result")
    b.v.require(rows==13620 and current==pilot["trials"] and len(b.inv.residuals(current,candidates))==8,"Pilot replay")
    log("VP05_SHELL08_PILOT_PASS",rows=rows,residuals=8)
    ROOT.mkdir(exist_ok=True)
    summaries=[]
    for rid in range(MAX_ROUNDS):
        count=b.inv.residuals(current,candidates)
        if not count:break
        # Two rounds of zero-dot candidates first, then allow one-dot candidates.
        dots=int(rid>=2)
        todo=propose(count,seen,kernel,dots)
        log("VP05_SHELL08_PLAN",round=rid,dots=dots,seeds=len(todo),residuals=len(count))
        for i,ex in enumerate(todo):
            guard();path=ROOT/f"round{rid:02d}_seed{i:02d}.json"
            before=current
            if path.exists():
                saved=b.v.load(path)
                b.v.require(saved["pilot_sha256"]==PILOT_SHA and saved["seed"]==list(ex) and saved["before"]==before,"Resume scope")
                records=saved["rows"]
            else:
                b.v.require(on_complete is None,"Required Shell08 checkpoint missing")
                records=[record(ex,ij) for ij in sorted(kernel)]
            insert(ex,records);current=checks()
            b.v.require(all(x["candidate_relations"]==0 for x in current),"Candidate relation detected")
            payload={"pilot_sha256":PILOT_SHA,"round":rid,"seed":list(ex),"rows":records,"before":before,"after":current,"full_closure_proven":False}
            if on_complete is None:pins[str(path)]=b.s.common.save(path,payload)
            else:
                b.v.require(b.v.load(path)==payload,"Shell08 checkpoint replay")
                pins[str(path)]=b.v.digest(path)
            stats={"round":rid,"done":i+1,"total":len(todo),"rows":rows,"residuals":len(b.inv.residuals(current,candidates)),"ready_both":sum(all(x["targets"][j]["candidate_only"] for x in current) for j in range(8))}
            summaries.append(stats);log("VP05_SHELL08_SEED",**stats,metrics=[e.metrics() for e in engines])
            if not b.inv.residuals(current,candidates):break
    b.r.check_pins(pins)
    result={"status":"VP05_SHELL08_NOT_CLOSURE","pilot_sha256":PILOT_SHA,"rows":rows,"steps":summaries,"trials":current,"evidence":pins,"full_closure_proven":False}
    if on_complete is not None:
        b.v.require(b.v.load(ROOT/"summary.json")==result,"Shell08 summary replay")
        on_complete(engines=engines,seen=seen,rows=rows,current=current,pins=pins,deadline=deadline,kernel=kernel,candidates=candidates,record=record,insert=insert,checks=checks,guard=guard)
        return
    b.s.common.save(ROOT/"summary.json",result)
    log(result["status"],rows=rows,residuals=len(b.inv.residuals(current,candidates)))

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=12:ap.error("Budget")
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        run(args.hours)
if __name__=="__main__":main()
