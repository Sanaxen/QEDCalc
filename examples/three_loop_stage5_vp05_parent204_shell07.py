"""Pinned Shell06 replay and bounded residual-seed pilot; modular only."""
import argparse, functools, json, time, shutil
from examples import three_loop_stage5_vp05_parent204_shell06 as prev
b=prev.base
ROOT=prev.ROOT.parent/"vp05_stage5_parent204_shell07"
REPORT=prev.ROOT/"report_1796708934768813900.json"
SHA="089933007c6aa87261fea5fda90c7766971216fd656f71871a1d9d185e8b79cb"

def pack(e):
    return {"prime":e.p,"pivots":[[list(k),[[list(j),v] for j,v in sorted(row.items())],e.trace[k][0],[list(j) for j in e.trace[k][1]]] for k,row in e.piv.items()],"terms":e.terms,"candidate_relations":e.candidate_relations}

def restore(data,candidates,deadline,rows):
    e=b.Measured(data["prime"],candidates,deadline,max_ops=300000000,max_terms=1000000,telemetry=True)
    for key,items,index,deps in data["pivots"]:
        k=tuple(key);row={tuple(j):v for j,v in items};ds=tuple(tuple(j) for j in deps)
        b.v.require(len(k)==12 and k not in candidates and k not in e.piv and len(row)==len(items) and row.get(k)==1 and all(len(j)==12 and type(v)==int and 0<v<e.p for j,v in row.items()),"Pivot shape")
        b.v.require(max((j for j in row if j not in candidates),key=b.f.e.b.c.key)==k and type(index)==int and 0<=index<rows and all(j in e.piv and e.trace[j][0]<index for j in ds),"Pivot dependency")
        e.piv[k]=row;e.trace[k]=(index,ds);e.terms+=len(row);e.guard(row)
    b.v.require(e.terms==data["terms"] and data["candidate_relations"]==0,"Pivot totals")
    return e

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--hours",type=float,default=2)
    args=ap.parse_args()
    if not 0<args.hours<=12:ap.error("Budget")
    deadline=time.monotonic()+args.hours*3600
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Shell07 budget")
        if shutil.disk_usage(ROOT.parent).free<b.r.FLOOR:raise RuntimeError("Disk reserve")
        b.f.e.b.a.memory()
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        b.r.check_pins({str(REPORT):SHA})
        report=b.v.load(REPORT);pins=report["evidence"]
        b.r.check_pins(pins)
        b.v.require(report["rows"]==13470 and report["shells"][-1]["low_ready_both"]==494 and report["full_closure_proven"] is False,"Report scope")
        ROOT.mkdir(exist_ok=True)
        dest=ROOT/"baseline.json"
        pre=b.v.load(b.c.AUDIT_DIR/b.s.stop.s.l.REPORT)
        b.v.require(b.v.digest(b.c.AUDIT_DIR/b.s.stop.s.l.REPORT)==b.s.stop.s.l.SHA and b.v.digest(b.c.DEFERRED_PATH)==pre["ledger_sha256"],"Preflight")
        candidates={b.gap.indices(x) for x in pre["candidate_masters"]}
        targets=b.s.pilot_targets()
        def checks(engines):
            return [{"point":list(pt),"rank":len(e.piv),"candidate_relations":e.candidate_relations,"targets":[e.target(k) for k in targets]} for pt,e in zip(b.old.POINTS,engines)]
        def export(**state):
            b.v.require(state["rows"]==13470 and state["current"]==report["trials"] and state["pins"]==pins,"Baseline report replay")
            payload={"report_sha256":SHA,"rows":13470,"seen":[list(k) for k in sorted(state["seen"])],"engines":[pack(e) for e in state["engines"]]}
            guard();digest=b.s.common.save(dest,payload)
            print("VP05_SHELL07_BASELINE_SAVED",digest,flush=True)
        if not dest.exists():
            b.run(max(0.001,(deadline-time.monotonic())/3600),300000000,continuation={"root":prev.ROOT,"audit_sha":prev.AUDIT_SHA,"checkpoint_sha":prev.CHECKPOINT_SHA,"max_terms":1000000,"telemetry":True,"on_complete":export})
        guard()
        cache=b.v.load(dest);cache_sha=b.v.digest(dest)
        b.v.require(cache["report_sha256"]==SHA and cache["rows"]==13470 and [x["prime"] for x in cache["engines"]]==[pt[0] for pt in b.old.POINTS],"Cache scope")
        engines=[restore(x,candidates,deadline,13470) for x in cache["engines"]]
        b.v.require(checks(engines)==report["trials"],"Restored targets")
        audit=b.v.load(prev.ROOT/"audit_s4d0.json")
        low=[k for d in range(5) for k in b.shell(d,0) if k not in candidates]
        b.v.require([[e.target(k) for k in low] for e in engines]==audit["low_checks"],"Restored low audit")
        seen={tuple(k) for k in cache["seen"]}
        b.v.require(len(seen)*15==13470,"Seed count")
        residual=b.inv.residuals(report["trials"],candidates)
        b.v.require(len(residual)==16,"Residual scope")
        spec=b.old.build_family_spec("VP05_full");kernel=b.old.build_kernel(spec.propagators)
        b.v.require(b.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
        reducers={sec:b.s.Extended(spec.propagators,sec,deadline) for sec in b.s.common.SECTORS}
        @functools.lru_cache(maxsize=4096)
        def reduce(k):
            guard();red=reducers[b.gap.sector(k)];b.a.begin_seed(red);return red.reduce(k)
        # Direct degree-five residual seeds only; no greedy probe pass.
        todo=sorted(k for k in residual if b.a.degrees(k)==(5,0) and k not in seen)
        b.v.require(all(b.eligible(k) for k in todo),"Seed scope")
        current=checks(engines);rows=13470
        for i,ex in enumerate(todo):
            guard();records=[]
            for ij in sorted(kernel):
                guard();raw=b.q.exact_row(ex,kernel[ij],*ij)
                blocked={k:v for k,v in raw.items() if k not in candidates and b.gap.sector(k) in reducers and b.a.degrees(k)[0]>6}
                sub,used,other=b.s.sub({k:v for k,v in raw.items() if k not in blocked},reducers,reduce,candidates)
                sub.update(blocked)
                records.append({"operator":list(ij),"raw":b.p.encode(raw),"substituted":b.p.encode(sub),"analytic":b.p.encode(used),"blocked":[list(k) for k in sorted(set(other)|set(blocked))]})
                for e,pt in zip(engines,b.old.POINTS):e.insert_source(b.p.field_row(sub,pt),rows)
                rows+=1
            after=checks(engines)
            payload={"baseline_sha256":cache_sha,"seed":list(ex),"rows":records,"before":current,"after":after,"full_closure_proven":False}
            b.s.common.save(ROOT/f"seed{i:03d}.json",payload)
            current=after
            print("VP05_SHELL07_SEED",json.dumps({"done":i+1,"total":len(todo),"rows":rows,"residuals":len(b.inv.residuals(current,candidates)),"metrics":[e.metrics() for e in engines],"memory":b.process_memory()}),flush=True)
        b.r.check_pins({**pins,str(REPORT):SHA,str(dest):cache_sha})
        result={"status":"VP05_SHELL07_PILOT_NOT_CLOSURE","baseline_sha256":cache_sha,"rows":rows,"seeds":[list(k) for k in todo],"trials":current,"full_closure_proven":False}
        b.s.common.save(ROOT/"pilot.json",result)
        print(result["status"],flush=True)
if __name__=="__main__":main()
