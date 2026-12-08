"""Bounded low-degree complete seed shells; modular diagnostic only."""
import argparse, collections, functools, json, shutil, time
from examples import three_loop_stage5_vp05_parent204_shell03 as m
from examples import three_loop_vp05_parent_inverse as inv
s=m.s;f,p,a,old,sp,gap,q=m.f,m.p,m.a,m.old,m.sp,m.gap,m.q
c,r,v=m.c,m.r,m.v
SOURCE=m.ROOT/"report_1796693238917721900.json"
PREVIOUS=c.ROOT/"output"/"vp05_stage5_parent204_shell04"
ROOT=c.ROOT/"output"/"vp05_stage5_parent204_shell05"
MAX_ROUNDS=7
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


class Measured(s.exact.Trace):
    def __init__(self,*args):
        super().__init__(*args)
        self.peak_fill=0
        self.phase="insertion"
    def guard(self,row):
        self.peak_fill=max(self.peak_fill,len(row))
        if self.ops>p.MAX_OPS or len(row)>p.MAX_FILL or self.terms>p.MAX_TERMS:
            print("VP05_SHELL05_CAP",json.dumps(self.metrics()),flush=True)
        super().guard(row)
    def metrics(self):
        return {"phase":self.phase,"ops":self.ops,"peak_fill":self.peak_fill,"pivot_terms":self.terms,"rank":len(self.piv),"candidate_relations":self.candidate_relations}

def compositions(total,n):
    if n==1:
        yield (total,)
    else:
        for i in range(total+1):
            for tail in compositions(total-i,n-1):yield (i,)+tail

def shell(degree,dots):
    slots=[i for i,x in enumerate(s.BASE) if not x]
    lines=[i for i,x in enumerate(s.BASE) if x]
    for nums in compositions(degree,len(slots)):
        for ds in compositions(dots,len(lines)):
            ex=list(s.BASE)
            for i,n in zip(slots,nums):ex[i]=-n
            for i,n in zip(lines,ds):ex[i]+=n
            yield tuple(ex)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--hours",type=float,default=2)
    args=ap.parse_args()
    if not 0<args.hours<=12:ap.error("Budget <=12 hours")
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={s.stop.F},"Registry scope")
        run(args.hours)

def run(hours):
    start=time.monotonic();deadline=start+hours*3600
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Shell05 budget")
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
    engines=[Measured(pt[0],candidates,deadline) for pt in old.POINTS]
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
    log("VP05_SHELL05_BASELINE",rows=rows,residuals=len(count),occurrences=sum(count.values()))
    summaries=[]
    def record(ex):
        result=[]
        for ij in sorted(kernel):
            guard();raw=q.exact_row(ex,kernel[ij],*ij)
            sub,used,blocked=substitute(raw)
            result.append({"operator":list(ij),"raw":p.encode(raw),"substituted":p.encode(sub),"analytic":p.encode(used),"blocked":[list(k) for k in blocked]})
        return result

    # Replay all seven completed Shell04 rounds without the expensive probes.
    for rid in range(7):
        guard();src=PREVIOUS/f"round{rid:02d}.json"
        if rid==6:v.require(v.digest(src)=="958c0530abdd182c7ebfde9f96ef6e6540ec22308c5770d3c48e0a602cb09b5a","Uploaded checkpoint SHA")
        pins[str(src)]=v.digest(src);saved=v.load(src)
        v.require(saved["source_sha256"]==sha and saved["round"]==rid and saved["before"]==current and len(saved["seeds"])==24,"Previous round scope")
        for item in saved["seeds"]:
            ex=tuple(item["seed"])
            v.require(eligible(ex) and ex not in seen and len(item["rows"])==15,"Previous seed")
            seen.add(ex)
            for rec,ij in zip(item["rows"],sorted(kernel)):
                guard()
                v.require(rec["operator"]==list(ij),"Previous operator")
                raw=q.exact_row(ex,kernel[ij],*ij)
                v.require(p.encode(raw)==rec["raw"],"Original IBP mismatch")
                values=m.checked_decode(rec["analytic"],True)
                blocked={k:x for k,x in raw.items() if k not in candidates and gap.sector(k) in reducers and a.degrees(k)[0]>6}
                sub,used,other=s.sub({k:x for k,x in raw.items() if k not in blocked},reducers,lambda k:values[k],candidates)
                sub.update(blocked)
                v.require(p.encode(sub)==rec["substituted"] and p.encode(used)==rec["analytic"] and [list(k) for k in sorted(set(other)|set(blocked))]==rec["blocked"],"Previous substitution replay")
                insert(sub)
        current=checks()
        v.require(current==saved["after"],"Previous round result mismatch")
        log("VP05_SHELL05_REPLAY",round=rid,rows=rows,metrics=[e.metrics() for e in engines])
    v.require(rows==4095 and len(inv.residuals(current,candidates))==65,"Shell04 final inventory")
    # Complete low-degree shell, in degree order, with bounded one-dot extension.
    # A complete seed shell is not a complete target reduction.
    schedule=[(d,j) for d in range(5) for j in (0,1)]
    summaries=[]
    low=[k for d in range(5) for k in shell(d,0) if k not in candidates]
    v.require(sum(len(list(shell(d,0))) for d in range(5))==495,"Low shell size")
    for degree,dots in schedule:
        todo=[k for k in shell(degree,dots) if k not in seen]
        for offset in range(0,len(todo),16):
            guard();batch=todo[offset:offset+16];dest=ROOT/f"s{degree}d{dots}_{offset:05d}.json"
            before=current
            records=[]
            for ex in batch:
                guard();records.append({"seed":list(ex),"rows":record(ex)})
            for ex,item in zip(batch,records):
                seen.add(ex)
                for rec in item["rows"]:insert(m.checked_decode(rec["substituted"]))
            for e in engines:e.phase="target"
            current=checks()
            for e in engines:e.phase="insertion"
            payload={"source_sha256":sha,"degree":degree,"dots":dots,"offset":offset,"before":before,"seeds":records,"after":current,"full_closure_proven":False}
            pins[str(dest)]=s.common.save(dest,payload)
            log("VP05_SHELL05_BATCH",degree=degree,dots=dots,done=offset+len(batch),total=len(todo),rows=rows,metrics=[e.metrics() for e in engines])
        for e in engines:e.phase="low_target_audit"
        lowchecks=[[e.target(k) for k in low] for e in engines]
        for e in engines:e.phase="insertion"
        ready=[sum(t["candidate_only"] for t in result) for result in lowchecks]
        stats={"degree":degree,"dots":dots,"rows":rows,"low_ready":ready,"low_total":len(low),"seven_ready":[sum(t["candidate_only"] for i,t in enumerate(x["targets"]) if i!=4) for x in current],"target5_ready":[x["targets"][4]["candidate_only"] for x in current],"residuals":len(inv.residuals(current,candidates))}
        summaries.append(stats);log("VP05_SHELL05_SHELL",**stats)
        if all(t["candidate_only"] for x in current for t in x["targets"]):break
    r.check_pins(pins)
    payload={"status":"VP05_PARENT204_SHELL05_NOT_CLOSURE","source_sha256":sha,"rows":rows,"shells":summaries,"trials":current,"evidence":pins,"full_closure_proven":False}
    dest=ROOT/f"report_{time.time_ns()}.json"
    with dest.open("x",encoding="utf-8") as out:json.dump(payload,out,indent=2)
    log(payload["status"],report=str(dest),rows=rows)
if __name__=="__main__":main()
