"""Bounded low-degree complete seed shells; modular diagnostic only."""
import argparse, collections, functools, json, shutil, time
import os, sys
from examples import three_loop_stage5_vp05_parent204_shell03 as m
from examples import three_loop_vp05_parent_inverse as inv
s=m.s;f,p,a,old,sp,gap,q=m.f,m.p,m.a,m.old,m.sp,m.gap,m.q
c,r,v=m.c,m.r,m.v
SOURCE=m.ROOT/"report_1796693238917721900.json"
PREVIOUS=c.ROOT/"output"/"vp05_stage5_parent204_shell04"
ROOT=c.ROOT/"output"/"vp05_stage5_parent204_shell05"
DEFAULT_MAX_OPS=30000000
HARD_MAX_OPS=300000000

def eligible(ex):
    return gap.sector(ex)==204 and q.scope(ex,8,6,2)

HARD_MAX_TERMS=1000000

def process_memory():
    """Current and peak resident memory of this Python process, in bytes."""
    try:
        if os.name=="nt":
            import ctypes
            from ctypes import wintypes
            class Counters(ctypes.Structure):
                _fields_=[("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in ("PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage","QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
            kernel=ctypes.WinDLL("kernel32",use_last_error=True)
            kernel.GetCurrentProcess.restype=wintypes.HANDLE
            fn=ctypes.WinDLL("psapi",use_last_error=True).GetProcessMemoryInfo
            fn.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
            fn.restype=wintypes.BOOL
            counters=Counters();counters.cb=ctypes.sizeof(counters)
            if not fn(kernel.GetCurrentProcess(),ctypes.byref(counters),counters.cb):
                raise OSError(ctypes.get_last_error(),"GetProcessMemoryInfo")
            return {"rss_bytes":counters.WorkingSetSize,"peak_rss_bytes":counters.PeakWorkingSetSize,
                    "process_commit_bytes":counters.PagefileUsage,"peak_process_commit_bytes":counters.PeakPagefileUsage,"source":"windows_psapi"}
        if sys.platform.startswith("linux"):
            fields={}
            with open("/proc/self/status",encoding="utf-8") as src:
                for line in src:
                    if line.startswith(("VmRSS:","VmHWM:","VmSwap:")):
                        key,value=line.split(":",1);fields[key]=int(value.split()[0])*1024
            return {"rss_bytes":fields["VmRSS"],"peak_rss_bytes":fields["VmHWM"],"process_swap_bytes":fields.get("VmSwap"),"source":"proc_status"}
        return {"source":"unsupported_platform"}
    except (OSError,KeyError,ValueError,AttributeError) as exc:
        return {"source":"unavailable","error":str(exc)}

class Measured(s.exact.Trace):
    hard_ops=HARD_MAX_OPS
    hard_terms=HARD_MAX_TERMS
    def __init__(self,*args,max_ops=DEFAULT_MAX_OPS,max_terms=None,telemetry=False):
        super().__init__(*args)
        if not p.MAX_OPS<=max_ops<=self.hard_ops:raise ValueError("Operation budget")
        self.max_ops=max_ops
        self.max_terms=p.MAX_TERMS if max_terms is None else max_terms
        if not p.MAX_TERMS<=self.max_terms<=self.hard_terms:raise ValueError("Pivot term budget")
        self.telemetry=telemetry
        self.peak_fill=0
        self.phase="insertion"
        self.phase_ops=collections.Counter()
        self.last_memory_ops=0
    def guard(self,row):
        self.peak_fill=max(self.peak_fill,len(row))
        if time.monotonic()>=self.deadline:raise TimeoutError("Parent modular budget")
        reasons=[]
        if self.ops>self.max_ops:reasons.append("operations")
        if len(row)>p.MAX_FILL:reasons.append("row_fill")
        if self.terms>self.max_terms:reasons.append("pivot_terms")
        if reasons:
            print("VP05_SHELL05_CAP",json.dumps({"reasons":reasons,**self.metrics(),**({"process_memory":process_memory()} if self.telemetry else {})}),flush=True)
            raise RuntimeError("Parent modular cap")
        if self.ops-self.last_memory_ops>=1024 or self.ops==0:
            f.e.b.a.memory()
            self.last_memory_ops=self.ops
    def subtract(self,row,pivot,coef):
        before=self.ops
        try:super().subtract(row,pivot,coef)
        finally:self.phase_ops[self.phase]+=self.ops-before
    def metrics(self):
        return {"phase":self.phase,"ops":self.ops,"max_ops":self.max_ops,
                "phase_ops":dict(self.phase_ops),"peak_fill":self.peak_fill,
                "pivot_terms":self.terms,"max_terms":self.max_terms,"rank":len(self.piv),"candidate_relations":self.candidate_relations}

def low_inventory(lowchecks,candidates):
    ready=[{tuple(t["target"]) for t in point if t["candidate_only"]} for point in lowchecks]
    both=ready[0]&ready[1]
    return {"ready_both":len(both),"by_degree":{str(d):sum(a.degrees(k)[0]==d for k in both) for d in range(5)},
            "ready_keys_both":[list(k) for k in sorted(both)]}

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
    ap.add_argument("--max-ops",type=int,default=DEFAULT_MAX_OPS)
    args=ap.parse_args()
    if not p.MAX_OPS<=args.max_ops<=HARD_MAX_OPS:ap.error("Operation budget outside permitted range")
    if not 0<args.hours<=12:ap.error("Budget <=12 hours")
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={s.stop.F},"Registry scope")
        run(args.hours,args.max_ops)

def run(hours,max_ops=DEFAULT_MAX_OPS,*,continuation=None):
    root=ROOT if continuation is None else continuation["root"]
    tag="VP05_SHELL05" if continuation is None else "VP05_SHELL06"
    telemetry=continuation is not None and continuation.get("telemetry",False)
    max_terms=p.MAX_TERMS if continuation is None else continuation.get("max_terms",p.MAX_TERMS)
    start=time.monotonic();deadline=start+hours*3600
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Shell05 budget")
        if shutil.disk_usage(c.ROOT/"output").free<r.FLOOR:raise RuntimeError("Disk reserve")
        f.e.b.a.memory()
    def log(tag,**kw):
        print(tag,json.dumps({"elapsed_s":round(time.monotonic()-start,2),"free_bytes":shutil.disk_usage(c.ROOT/"output").free,**({"process_memory":process_memory()} if telemetry else {}),**kw}),flush=True)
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
    engines=[Measured(pt[0],candidates,deadline,max_ops=max_ops,max_terms=max_terms,telemetry=telemetry) for pt in old.POINTS]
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
    for e in engines:e.phase="target"
    current=checks()
    for e in engines:e.phase="insertion"
    v.require(len(data["trials"])==2 and all(all(x[k]==y[k] for k in x) for x,y in zip(current,data["trials"])),"Baseline replay")
    count=inv.residuals(current,candidates)
    v.require(all(gap.sector(k)==204 for k in count),"Residual scope")
    root.mkdir(exist_ok=True)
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
        for e in engines:e.phase="target"
        current=checks()
        for e in engines:e.phase="insertion"
        v.require(current==saved["after"],"Previous round result mismatch")
        log("VP05_SHELL05_REPLAY",round=rid,rows=rows,metrics=[e.metrics() for e in engines])
    v.require(rows==4095 and len(inv.residuals(current,candidates))==65,"Shell04 final inventory")
    # Complete low-degree shell, in degree order, with bounded one-dot extension.
    # A complete seed shell is not a complete target reduction.
    schedule=[(d,j) for d in range(5) for j in (0,1)] if continuation is None else [(d,j) for d in range(3) for j in (0,1)]+[(3,0),(4,0)]
    summaries=[]
    low=[k for d in range(5) for k in shell(d,0) if k not in candidates]
    v.require(sum(len(list(shell(d,0))) for d in range(5))==495,"Low shell size")
    for degree,dots in schedule:
        replay_only=continuation is not None and (degree,dots)!=(4,0)
        stage_root=ROOT if replay_only else root
        todo=[k for k in shell(degree,dots) if k not in seen]
        for offset in range(0,len(todo),16):
            guard();batch=todo[offset:offset+16];dest=stage_root/f"s{degree}d{dots}_{offset:05d}.json"
            if replay_only:v.require(dest.is_file(),"Required Shell05 checkpoint missing")
            before=current
            records=[]
            if dest.exists():
                saved=v.load(dest)
                v.require(saved["source_sha256"]==sha and saved["degree"]==degree and saved["dots"]==dots and saved["offset"]==offset and saved["before"]==before and [x["seed"] for x in saved["seeds"]]==[list(k) for k in batch],"Saved batch scope")
                # Recreate original IBP and replay saved analytic coefficient algebra.
                for ex,item in zip(batch,saved["seeds"]):
                    v.require(len(item["rows"])==15,"Saved batch row count")
                    for rec,ij in zip(item["rows"],sorted(kernel)):
                        guard();raw=q.exact_row(ex,kernel[ij],*ij)
                        v.require(rec["operator"]==list(ij) and p.encode(raw)==rec["raw"],"Saved batch original IBP")
                        values=m.checked_decode(rec["analytic"],True)
                        blocked={k:x for k,x in raw.items() if k not in candidates and gap.sector(k) in reducers and a.degrees(k)[0]>6}
                        sub,used,other=s.sub({k:x for k,x in raw.items() if k not in blocked},reducers,lambda k:values[k],candidates)
                        sub.update(blocked)
                        v.require(p.encode(sub)==rec["substituted"] and p.encode(used)==rec["analytic"] and [list(k) for k in sorted(set(other)|set(blocked))]==rec["blocked"],"Saved batch substitution")
                    records.append(item)
            else:
                for ex in batch:
                    guard();records.append({"seed":list(ex),"rows":record(ex)})
            for ex,item in zip(batch,records):
                seen.add(ex)
                for rec in item["rows"]:insert(m.checked_decode(rec["substituted"]))
            for e in engines:e.phase="target"
            current=checks()
            for e in engines:e.phase="insertion"
            payload={"source_sha256":sha,"degree":degree,"dots":dots,"offset":offset,"before":before,"seeds":records,"after":current,"full_closure_proven":False}
            if replay_only:
                v.require(v.load(dest)==payload,"Shell05 replay mismatch")
                pins[str(dest)]=v.digest(dest)
            else:pins[str(dest)]=s.common.save(dest,payload)
            log(tag+"_BATCH",degree=degree,dots=dots,done=offset+len(batch),total=len(todo),rows=rows,metrics=[e.metrics() for e in engines])
            if continuation is not None and (degree,dots,offset)==(4,0,144) and continuation.get("checkpoint_sha"):
                v.require(pins[str(dest)]==continuation["checkpoint_sha"] and rows==11655 and all(len(e.piv)==9105 and e.candidate_relations==0 for e in engines) and len(inv.residuals(current,candidates))==22,"Shell06 saved boundary mismatch")
                v.require(all(x["targets"][2]["candidate_only"] for x in current),"Target3 saved result")
                log(tag+"_SAVED_BOUNDARY_PASS",rows=rows,residuals=22,metrics=[e.metrics() for e in engines])
        for e in engines:e.phase="low_target_audit"
        lowchecks=[[e.target(k) for k in low] for e in engines]
        for e in engines:e.phase="insertion"
        ready=[sum(t["candidate_only"] for t in result) for result in lowchecks]
        stats={"degree":degree,"dots":dots,"rows":rows,"low_ready":ready,"low_total":len(low),"seven_ready":[sum(t["candidate_only"] for i,t in enumerate(x["targets"]) if i!=4) for x in current],"target5_ready":[x["targets"][4]["candidate_only"] for x in current],"residuals":len(inv.residuals(current,candidates))}
        inventory=low_inventory(lowchecks,candidates)
        audit_path=stage_root/f"audit_s{degree}d{dots}.json"
        audit={"source_sha256":sha,"degree":degree,"dots":dots,"rows":rows,"points":[list(pt) for pt in old.POINTS],
               "low_checks":lowchecks,"inventory":inventory,"full_closure_proven":False}
        if replay_only:
            v.require(audit_path.is_file() and v.load(audit_path)==audit,"Shell05 audit replay mismatch")
            pins[str(audit_path)]=v.digest(audit_path)
        else:pins[str(audit_path)]=s.common.save(audit_path,audit)
        stats.update({"low_ready_both":inventory["ready_both"],"low_ready_by_degree":inventory["by_degree"],"audit_sha256":pins[str(audit_path)]})
        summaries.append(stats);log(tag+"_SHELL",**stats)
        if continuation is not None and (degree,dots)==(3,0):
            v.require(rows==9255 and inventory["ready_both"]==211 and len(inv.residuals(current,candidates))==29 and all(len(e.piv)==7405 and e.candidate_relations==0 for e in engines),"Shell06 baseline scope")
            v.require(pins[str(audit_path)]==continuation["audit_sha"],"Uploaded Shell05 audit SHA")
            r.check_pins(pins)
            log(tag+"_BASELINE_PASS",rows=rows,metrics=[e.metrics() for e in engines])
        if all(t["candidate_only"] for x in current for t in x["targets"]):break
    r.check_pins(pins)
    if continuation is not None and continuation.get("on_complete") is not None:
        continuation["on_complete"](engines=engines,seen=seen,rows=rows,current=current,lowchecks=lowchecks,pins=pins,deadline=deadline)
        return
    payload={"status":"VP05_PARENT204_SHELL05_NOT_CLOSURE" if continuation is None else "VP05_PARENT204_SHELL06_NOT_CLOSURE","source_sha256":sha,"rows":rows,"shells":summaries,"metrics":[e.metrics() for e in engines],**({"process_memory":process_memory()} if telemetry else {}),"trials":current,"evidence":pins,"full_closure_proven":False}
    dest=root/f"report_{time.time_ns()}.json"
    with dest.open("x",encoding="utf-8") as out:json.dump(payload,out,indent=2)
    log(payload["status"],report=str(dest),rows=rows)
if __name__=="__main__":main()
