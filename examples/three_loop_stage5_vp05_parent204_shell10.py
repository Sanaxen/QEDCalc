"""Joint quotient-space diagnostic; no production pivot mutation."""
import argparse, collections, functools, json, shutil, time
from examples import three_loop_stage5_vp05_parent204_shell09 as prior
b=prior.b
ROOT=prior.ROOT.parent/"vp05_stage5_parent204_shell10"
SOURCE=prior.ROOT/"summary.json"
SHA="be0bbf40855cd3d402d77f105360af61f3538c118017ef7fe69fe556a3cd3029"
MAX_PROBES=192
MAX_FILL=20000
MAX_TERMS=250000
MAX_OPS=30000000

class Quotient:
    """Eliminate nuisance free columns before residual columns; protect masters."""
    def __init__(self,prime,residual,candidates,guard):
        self.p=prime;self.residual=set(residual);self.candidates=set(candidates)
        self.guard=guard;self.piv={};self.ops=0;self.terms=0;self.candidate_relations=0
    def key(self,k):
        return (2 if k not in self.residual and k not in self.candidates else 1 if k in self.residual else 0,k)
    def check(self,row):
        self.guard()
        if len(row)>MAX_FILL or self.ops>MAX_OPS or self.terms>MAX_TERMS:
            raise RuntimeError("Local quotient size cap")
    def subtract(self,row,pivot,c):
        for k,v in pivot.items():
            x=(row.get(k,0)-c*v)%self.p
            if x:row[k]=x
            else:row.pop(k,None)
        self.ops+=len(pivot);self.check(row)
    def insert(self,row):
        row=dict(row)
        while row:
            self.check(row)
            lead=max(row,key=self.key)
            if lead in self.candidates:
                self.candidate_relations+=1
                return
            if lead not in self.piv:
                iv=pow(row[lead],-1,self.p)
                self.piv[lead]={k:v*iv%self.p for k,v in row.items()}
                self.terms+=len(row);self.check(row);return
            self.subtract(row,self.piv[lead],row[lead])
    def normal(self,row):
        row=dict(row);free={}
        while row:
            self.check(row);lead=max(row,key=self.key)
            if lead in self.piv:self.subtract(row,self.piv[lead],row[lead])
            else:free[lead]=row.pop(lead)
        return free
    def metrics(self):
        n=sum(k not in self.residual for k in self.piv)
        return {"rank":len(self.piv),"nuisance_rank":n,"residual_relation_rank":len(self.piv)-n,"candidate_relations":self.candidate_relations,"terms":self.terms,"ops":self.ops}

def proposals(frontier,seen,kernel,attempted,limit):
    queues=[]
    for k in sorted(frontier):
        pairs=set()
        for ex,ijs in b.inv.inverse_seeds(k,kernel).items():
            if ex not in seen and b.eligible(ex) and b.a.degrees(ex) in ((5,0),(6,0),(5,1),(6,1),(5,2),(6,2)):
                pairs.update((ex,ij) for ij in ijs if (ex,ij) not in attempted)
        queues.append(collections.deque(sorted(pairs,key=lambda x:(b.a.degrees(x[0]),x))))
    out=[];used=set()
    while any(queues) and len(out)<limit:
        for q in queues:
            while q and q[0] in used:q.popleft()
            if q and len(out)<limit:
                x=q.popleft();out.append(x);used.add(x)
    return out

def diagnostic(**state):
    engines=state["engines"];seen=state["seen"];rows=state["rows"]
    current=state["current"];pins=dict(state["pins"]);kernel=state["kernel"]
    candidates=state["candidates"];record=state["record"];guard=state["guard"]
    start=time.monotonic()
    def log(tag,**kw):
        print(tag,json.dumps({"elapsed_s":round(time.monotonic()-start,2),"free_bytes":shutil.disk_usage(ROOT.parent).free,"memory":b.process_memory(),**kw}),flush=True)
    expected=b.v.load(SOURCE);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    residual=set(b.inv.residuals(current,candidates))
    b.v.require(rows==14580 and current==expected["trials"] and len(residual)==7 and all(len(e.piv)==11125 for e in engines),"Shell09 boundary")
    ROOT.mkdir(exist_ok=True)
    local=[Quotient(e.p,residual,candidates,guard) for e in engines]
    attempted=set();frontier=set(residual);history=[]
    def audit():
        results=[]
        for q,trial in zip(local,current):
            results.append([{"target":t["target"],"candidate_only":all(k in candidates for k in rem),"remainder":[[list(k),v] for k,v in sorted(rem.items())]} for t in trial["targets"] for rem in [q.normal({tuple(k):v for k,v in t["remainder"]})]])
        return results
    def ready(checks):
        return [i+1 for i in range(8) if all(x[i]["candidate_only"] for x in checks)]
    log("VP05_SHELL10_BASELINE_PASS",rows=rows,metrics=[e.metrics() for e in engines])
    # Two waves: direct residual inverse shifts, then inverse shifts of
    # nuisance columns coupled to residuals in local pivot rows.
    for wave in range(2):
        if wave:
            trial=audit()
            counts=collections.Counter(tuple(k) for point in trial for t in point for k,v in t["remainder"] if tuple(k) not in candidates and tuple(k) not in residual)
            # Nuisance-first ordering keeps nuisance keys out of residual-only
            # target remainders. Inspect nuisance pivot rows coupled to residuals
            # instead, including their other nuisance columns.
            for q in local:
                for lead,row in q.piv.items():
                    if lead not in residual and set(row)&residual:
                        counts.update(k for k in row if k not in candidates and k not in residual)
            frontier=set(sorted(counts,key=lambda k:(-counts[k],k))[:16])|residual
        pairs=proposals(frontier,seen,kernel,attempted,MAX_PROBES//2)
        log("VP05_SHELL10_PLAN",wave=wave,probes=len(pairs),frontier=len(frontier))
        for i,(ex,ij) in enumerate(pairs):
            guard();attempted.add((ex,ij))
            path=ROOT/f"wave{wave}_probe{i:03d}.json"
            # Existing records are regenerated algebraically and normalized
            # again, never treated as trusted row-space certificates.
            if path.exists():
                saved=b.v.load(path)
                b.v.require(saved["source_sha256"]==SHA and saved["seed"]==list(ex) and saved["operator"]==list(ij),"Probe scope")
                rec=record(ex,ij,b.m.checked_decode(saved["record"]["analytic"],True))
                b.v.require(rec==saved["record"],"Probe original IBP replay")
            else:rec=record(ex,ij)
            sub=b.m.checked_decode(rec["substituted"])
            for e in engines:e.phase="quotient_probe"
            normals=[b.inv.normal(b.p.field_row(sub,pt),e) for pt,e in zip(b.old.POINTS,engines)]
            for q,n in zip(local,normals):q.insert(n)
            b.v.require(all(q.candidate_relations==0 for q in local),"Local candidate relation detected")
            payload={"source_sha256":SHA,"seed":list(ex),"operator":list(ij),"record":rec,"normal_forms":[[[list(k),v] for k,v in sorted(n.items())] for n in normals],"full_closure_proven":False}
            pins[str(path)]=b.s.common.save(path,payload)
            trial=audit()
            if (i+1)%8==0 or i+1==len(pairs) or len(ready(trial))>3:
                log("VP05_SHELL10_PROBE",wave=wave,done=i+1,total=len(pairs),ready_both=ready(trial),local=[q.metrics() for q in local],global_metrics=[e.metrics() for e in engines])
            if len(ready(trial))>3:break
        trial=audit()
        history.append({"wave":wave,"attempted":len(attempted),"ready_both":ready(trial),"local":[q.metrics() for q in local]})
        if len(ready(trial))>3:break
    for e in engines:e.phase="insertion"
    b.r.check_pins(pins)
    trial=audit()
    result={"status":"VP05_SHELL10_QUOTIENT_DIAGNOSTIC_NOT_CLOSURE","source_sha256":SHA,"baseline_rows":rows,"probe_count":len(attempted),"history":history,"ready_both":ready(trial),"trials":trial,"evidence":pins,"production_rows_added":0,"full_closure_proven":False}
    b.s.common.save(ROOT/"summary.json",result)
    log(result["status"],probes=len(attempted),ready_both=ready(trial),local=[q.metrics() for q in local])

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=12:ap.error("Budget")
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        b.r.check_pins({str(SOURCE):SHA})
        prior.prior.run(args.hours,on_complete=functools.partial(prior.continuation,on_complete=diagnostic))
if __name__=="__main__":main()
