"""Bounded, two-point normal-form ranked inverse IBP continuation."""
import argparse, collections, json, time, shutil
from examples import three_loop_stage5_vp05_parent204_shell08 as prior
b=prior.b
ROOT=prior.ROOT.parent/"vp05_stage5_parent204_shell09"
SOURCE=prior.ROOT/"summary.json"
SHA="90c6d487d28feb9474339c050c2db731305076a96a9115afbd9120a306fa034c"
ROUNDS=4
PROBES=128
BATCH=8

def proposals(count,seen,kernel,limit=PROBES):
    # Round-robin residual coverage; deduplicate actual (seed,operator) probes.
    queues=[]
    for k in sorted(count):
        pairs=[]
        for ex,ijs in b.inv.inverse_seeds(k,kernel).items():
            if ex not in seen and b.eligible(ex) and b.a.degrees(ex) in ((5,0),(6,0),(5,1),(6,1)):
                pairs.extend((ex,ij) for ij in ijs)
        queues.append(collections.deque(sorted(set(pairs),key=lambda x:(b.a.degrees(x[0])[1],b.a.degrees(x[0])[0],x))))
    result=[];used=set()
    while any(queues) and len(result)<limit:
        for queue in queues:
            while queue and queue[0] in used:queue.popleft()
            if queue and len(result)<limit:
                pair=queue.popleft();used.add(pair);result.append(pair)
    return result

def score(normals,candidates,count):
    free=[set(row)-candidates for row in normals]
    hits=[keys&set(count) for keys in free]
    if not all(hits):return None
    leads=[max(keys,key=b.f.e.b.c.key,default=None) for keys in free]
    return (sum(k in count for k in leads),len(hits[0]&hits[1]),-sum(len(keys-set(count)) for keys in free),sum(sum(count[k] for k in h) for h in hits))

def select(ranked,limit=BATCH):
    # First cover distinct residuals, then fill by score.
    ordered=sorted(ranked,key=lambda x:(tuple(-v for v in x[0]),x[1],x[2]))
    selected=[];used=set();covered=set()
    for fresh in (True,False):
        for sc,ex,ij,hits in ordered:
            if ex in used or (fresh and not set(hits)-covered):continue
            selected.append((ex,ij,sc));used.add(ex);covered.update(hits)
            if len(selected)>=limit:return selected
    return selected

def continuation(*,on_complete=None,**state):
    engines=state["engines"];seen=state["seen"];rows=state["rows"]
    current=state["current"];pins=state["pins"];kernel=state["kernel"]
    candidates=state["candidates"];record=state["record"];insert=state["insert"]
    checks=state["checks"];guard=state["guard"]
    start=time.monotonic()
    def log(tag,**kw):
        print(tag,json.dumps({"continuation_elapsed_s":round(time.monotonic()-start,2),"free_bytes":shutil.disk_usage(ROOT.parent).free,"memory":b.process_memory(),**kw}),flush=True)
    expected=b.v.load(SOURCE)
    b.v.require(rows==14100 and current==expected["trials"] and len(b.inv.residuals(current,candidates))==7,"Shell08 boundary")
    pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    ROOT.mkdir(exist_ok=True)
    summaries=[]
    log("VP05_SHELL09_BASELINE_PASS",rows=rows,metrics=[e.metrics() for e in engines])
    for rid in range(ROUNDS):
        count=b.inv.residuals(current,candidates)
        if not count:break
        plan=ROOT/f"round{rid:02d}_plan.json"
        before=current
        if plan.exists():
            payload=b.v.load(plan)
            b.v.require(payload["source_sha256"]==SHA and payload["round"]==rid and payload["before"]==before,"Plan scope")
            selected=[(tuple(x[0]),tuple(x[1]),tuple(x[2])) for x in payload["selected"]]
            b.v.require(len(selected)<=BATCH and len({x[0] for x in selected})==len(selected) and all(ex not in seen and b.eligible(ex) and ij in kernel for ex,ij,_ in selected),"Plan seeds")
        else:
            b.v.require(on_complete is None,"Required Shell09 plan missing")
            ranked=[];pairs=proposals(count,seen,kernel)
            t=time.monotonic();ops=[e.ops for e in engines]
            for e in engines:e.phase="probe"
            for i,(ex,ij) in enumerate(pairs):
                guard();rec=record(ex,ij)
                sub=b.m.checked_decode(rec["substituted"])
                normals=[b.inv.normal(b.p.field_row(sub,pt),e) for e,pt in zip(engines,b.old.POINTS)]
                sc=score(normals,candidates,count)
                if sc is not None:
                    hits=sorted((set(normals[0])&set(normals[1]))&set(count))
                    ranked.append((sc,ex,ij,hits))
                if (i+1)%16==0:log("VP05_SHELL09_PROBE",round=rid,done=i+1,total=len(pairs),qualified=len(ranked),probe_ops=[e.ops-o for e,o in zip(engines,ops)])
            for e in engines:e.phase="insertion"
            selected=select(ranked)
            payload={"source_sha256":SHA,"round":rid,"before":before,"probe_count":len(pairs),"qualified":len(ranked),"selected":[[list(ex),list(ij),list(sc)] for ex,ij,sc in selected]}
            guard();b.s.common.save(plan,payload)
            log("VP05_SHELL09_PROBE_DONE",round=rid,probes=len(pairs),qualified=len(ranked),selected=len(selected),probe_s=round(time.monotonic()-t,2),probe_ops=[e.ops-o for e,o in zip(engines,ops)])
        pins[str(plan)]=b.v.digest(plan)
        if not selected:break
        for i,(ex,ij,sc) in enumerate(selected):
            guard();path=ROOT/f"round{rid:02d}_seed{i:02d}.json";before=current
            if path.exists():
                saved=b.v.load(path)
                b.v.require(saved["source_sha256"]==SHA and saved["seed"]==list(ex) and saved["before"]==before,"Seed resume")
                records=saved["rows"]
            else:
                b.v.require(on_complete is None,"Required Shell09 seed missing")
                records=[record(ex,j) for j in sorted(kernel)]
            t=time.monotonic();ops=[e.ops for e in engines]
            insert(ex,records);rows+=len(records);current=checks()
            b.v.require(all(x["candidate_relations"]==0 for x in current),"Candidate relation detected")
            result={"source_sha256":SHA,"round":rid,"seed":list(ex),"rows":records,"before":before,"after":current,"full_closure_proven":False}
            if on_complete is None:pins[str(path)]=b.s.common.save(path,result)
            else:
                b.v.require(b.v.load(path)==result,"Shell09 seed replay mismatch")
                pins[str(path)]=b.v.digest(path)
            stats={"round":rid,"done":i+1,"rows":rows,"residuals":len(b.inv.residuals(current,candidates)),"ready_both":sum(all(x["targets"][j]["candidate_only"] for x in current) for j in range(8))}
            summaries.append(stats);log("VP05_SHELL09_SEED",**stats,insertion_s=round(time.monotonic()-t,2),insertion_and_checks_ops=[e.ops-o for e,o in zip(engines,ops)],metrics=[e.metrics() for e in engines])
            if not b.inv.residuals(current,candidates):break
    b.r.check_pins(pins)
    result={"status":"VP05_SHELL09_NOT_CLOSURE","source_sha256":SHA,"rows":rows,"steps":summaries,"trials":current,"evidence":pins,"full_closure_proven":False}
    if on_complete is not None:
        b.v.require(b.v.load(ROOT/"summary.json")==result,"Shell09 summary replay")
        on_complete(**{**state,"rows":rows,"current":current,"pins":pins})
        return
    b.s.common.save(ROOT/"summary.json",result)
    log("VP05_SHELL09_NOT_CLOSURE",rows=rows,residuals=len(b.inv.residuals(current,candidates)))

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=12:ap.error("Budget")
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        b.r.check_pins({str(SOURCE):SHA})
        prior.run(args.hours,on_complete=continuation)
if __name__=="__main__":main()
