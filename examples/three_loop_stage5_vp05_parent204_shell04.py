"""Bounded inverse search on the saved shell03 parent204 system."""
import argparse, collections, functools, json, shutil, time
from examples import three_loop_stage5_vp05_parent204_shell03 as m
from examples import three_loop_vp05_parent_inverse as inv
s=m.s;f,p,a,old,sp,gap,q=m.f,m.p,m.a,m.old,m.sp,m.gap,m.q
c,r,v=m.c,m.r,m.v
SOURCE=m.ROOT/"report_1796693238917721900.json"
ROOT=c.ROOT/"output"/"vp05_stage5_parent204_shell04"
MAX_ROUNDS=12
MAX_PROBES=384
BATCH=24

def eligible(ex):
    return gap.sector(ex)==204 and q.scope(ex,8,6,2)

def proposals(count,seen,kernel):
    hits=collections.defaultdict(set)
    for k in sorted(count):
        for ex,ops in inv.inverse_seeds(k,kernel).items():
            if ex in seen or not eligible(ex):continue
            for ij in ops:hits[ex,ij].add(k)
    return sorted(hits,key=lambda t:(-sum(count[k] for k in hits[t]),a.degrees(t[0]),t))[:MAX_PROBES]

def run(hours):
    start=time.monotonic();deadline=start+hours*3600
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Shell04 budget")
        if shutil.disk_usage(c.ROOT/"output").free<r.FLOOR:raise RuntimeError("Disk reserve")
        f.e.b.a.memory()
    def log(tag,**kw):
        print(tag,json.dumps({"elapsed_s":round(time.monotonic()-start,2),"free_bytes":shutil.disk_usage(c.ROOT/"output").free,**kw}),flush=True)
    guard();data=v.load(SOURCE);sha=v.digest(SOURCE)
    v.require(data["status"]=="VP05_PARENT204_SHELL03_NOT_CLOSURE" and data["source_sha256"]==m.SHA and data["full_closure_proven"] is False,"Source scope")
    v.require(data["counts"]=={"raw_terms":18241,"baseline_terms":17219,"extended_terms":15479,"blocked_rows":0},"Source counts")
    pins=dict(data["evidence"]);pins[str(SOURCE)]=sha
    r.check_pins(pins)
    prepath=c.AUDIT_DIR/s.stop.s.l.REPORT
    v.require(v.digest(prepath)==s.stop.s.l.SHA,"Preflight SHA")
    pre=v.load(prepath)
    v.require(v.digest(c.DEFERRED_PATH)==pre["ledger_sha256"],"Ledger")
    candidates={gap.indices(x) for x in pre["candidate_masters"]}
    targets=s.pilot_targets();seeds=s.schedule(targets)
    v.require(len(candidates)==63 and None not in candidates and f.a.CAND in candidates and not set(targets)&candidates,"Candidates")
    spec=old.build_family_spec("VP05_full");kernel=old.build_kernel(spec.propagators)
    v.require(old.digest(kernel)==f.e.b.c.PIN,"Kernel")
    reducers={sec:s.Extended(spec.propagators,sec,deadline) for sec in s.common.SECTORS}
    pilot=v.load(a.PILOT)
    v.require(v.digest(a.PILOT)==a.SHA and all(reducers[k].map in pilot["maps"] for k in f.SECTORS),"Prior maps")
    ext=s.common.ROOT/"extension.json"
    v.require(str(ext) in pins and all(reducers[x["sector"]].map==x["map"] for x in v.load(ext)["results"]),"Extension maps")
    @functools.lru_cache(maxsize=4096)
    def reduce(k):
        guard();red=reducers[gap.sector(k)];a.begin_seed(red);return red.reduce(k)
    def substitute(raw):
        # Restrict all five analytic sectors to the previously supported s6,d4.
        blocked={k:x for k,x in raw.items() if k not in candidates and gap.sector(k) in reducers and a.degrees(k)[0]>6}
        sub,used,other=s.sub({k:x for k,x in raw.items() if k not in blocked},reducers,reduce,candidates)
        sub.update(blocked)
        return sub,used,sorted(set(other)|set(blocked))
    engines=[s.exact.Trace(pt[0],candidates,deadline) for pt in old.POINTS]
    seen=set(seeds);rows=0
    def insert(row):
        nonlocal rows
        guard()
        for eng,pt in zip(engines,old.POINTS):eng.insert_source(p.field_row(row,pt),rows)
        rows+=1
    def checks():
        return [{"point":list(pt),"rank":len(eng.piv),"candidate_relations":eng.candidate_relations,"targets":[eng.target(k) for k in targets]} for pt,eng in zip(old.POINTS,engines)]
    total=0
    for i,ex in enumerate(seeds):
        guard();src=m.ROOT/f"seed{i:04d}.json";base=s.ROOT/f"seed{i:04d}.json"
        v.require(str(src) in pins and str(base) in pins,"Seed pin")
        saved=v.load(src);original=v.load(base)
        v.require(saved["source_sha256"]==pins[str(base)] and saved["extension_sha256"]==pins[str(ext)] and saved["seed"]==list(ex) and original["seed"]==list(ex) and len(saved["rows"])==len(original["rows"])==15,"Seed identity")
        for rec,prev,ij in zip(saved["rows"],original["rows"],sorted(kernel)):
            v.require(rec["operator"]==prev["operator"]==list(ij),"Operator")
            row=m.replay_saved(prev,candidates)
            values=m.checked_decode(rec["analytic"],True)
            sub,used,blocked=s.sub(row,dict.fromkeys(s.common.NEW),lambda k:values[k],candidates)
            v.require(not blocked and not rec["blocked"] and p.encode(sub)==rec["substituted"] and p.encode(used)==rec["analytic"],"Extension replay")
            insert(sub);total+=len(sub)
    v.require(rows==1575 and total==15479,"Inventory")
    current=checks()
    v.require(len(data["trials"])==2 and all(all(x[k]==y[k] for k in x) for x,y in zip(current,data["trials"])),"Baseline replay")
    count=inv.residuals(current,candidates)
    v.require(all(gap.sector(k)==204 for k in count),"Residual scope")
    ROOT.mkdir(exist_ok=True)
    log("VP05_SHELL04_BASELINE",rows=rows,residuals=len(count),occurrences=sum(count.values()))
    summaries=[]
    def record(ex):
        result=[]
        for ij in sorted(kernel):
            guard();raw=q.exact_row(ex,kernel[ij],*ij)
            sub,used,blocked=substitute(raw)
            result.append({"operator":list(ij),"raw":p.encode(raw),"substituted":p.encode(sub),"analytic":p.encode(used),"blocked":[list(k) for k in blocked]})
        return result
    for rid in range(MAX_ROUNDS):
        count=inv.residuals(current,candidates)
        if not count:break
        dest=ROOT/f"round{rid:02d}.json"
        if dest.exists():
            saved=v.load(dest)
            v.require(saved["source_sha256"]==sha and saved["before"]==current,"Round resume scope")
            selected=[tuple(x["seed"]) for x in saved["seeds"]]
            v.require(len(selected)==len(set(selected)) and 0<len(selected)<=BATCH and all(eligible(k) and k not in seen for k in selected),"Resume seeds")
            records=saved["seeds"]
            for ex,rec in zip(selected,records):
                v.require(record(ex)==rec["rows"],"Round exact replay")
        else:
            ranked=[]
            probes=proposals(count,seen,kernel)
            for i,(ex,ij) in enumerate(probes):
                guard();raw=q.exact_row(ex,kernel[ij],*ij)
                if not set(raw)&set(count):continue
                sub,_,_=substitute(raw)
                normal=[inv.normal(p.field_row(sub,pt),eng) for pt,eng in zip(old.POINTS,engines)]
                hits=[set(x)&set(count) for x in normal]
                if all(hits):
                    leads=[max((k for k in x if k not in candidates),key=f.e.b.c.key,default=None) for x in normal]
                    score=(sum(k in count for k in leads),sum(sum(count[k] for k in h) for h in hits),-sum(len(set(x)-set(count)-candidates) for x in normal))
                    ranked.append((score,ex,ij))
                if (i+1)%32==0:log("VP05_SHELL04_PROBE",round=rid,done=i+1,total=len(probes))
            selected=[]
            for score,ex,ij in sorted(ranked,key=lambda x:(tuple(-z for z in x[0]),x[1],x[2])):
                if ex not in selected:selected.append(ex)
                if len(selected)==BATCH:break
            if not selected:
                log("VP05_SHELL04_NO_SELECTION",round=rid,probes=len(probes));break
            records=[]
            for i,ex in enumerate(selected):
                records.append({"seed":list(ex),"rows":record(ex)})
                log("VP05_SHELL04_NEW_SEED",round=rid,done=i+1,total=len(selected))
        for ex,rec in zip(selected,records):
            seen.add(ex)
            for row in rec["rows"]:insert(m.checked_decode(row["substituted"]))
        after=checks()
        payload={"source_sha256":sha,"round":rid,"before":current,"seeds":records,"after":after,"full_closure_proven":False}
        pins[str(dest)]=s.common.save(dest,payload)
        current=after
        remaining=inv.residuals(current,candidates)
        stat={"round":rid,"rows":rows,"added_seeds":len(selected),"residuals":len(remaining),"occurrences":sum(remaining.values()),"ready":[sum(t["candidate_only"] for t in x["targets"]) for x in current]}
        summaries.append(stat);log("VP05_SHELL04_ROUND",**stat)
    r.check_pins(pins)
    payload={"status":"VP05_PARENT204_SHELL04_NOT_CLOSURE","source_sha256":sha,"rounds":summaries,"rows":rows,"trials":current,"evidence":pins,"full_closure_proven":False}
    dest=ROOT/f"report_{time.time_ns()}.json"
    with dest.open("x",encoding="utf-8") as out:json.dump(payload,out,indent=2)
    log(payload["status"],report=str(dest),rows=rows,ready=[sum(t["candidate_only"] for t in x["targets"]) for x in current])
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=12:ap.error("Budget <=12 hours")
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={s.stop.F},"Registry scope")
        run(args.hours)
if __name__=="__main__":main()
