"""Read-only parent204 mandatory-target IBP substitution at Native08 p0.
This is a bounded transfer test, not a standard retention certificate.
"""
import argparse,json,struct,time,os,itertools
from collections import Counter
from pathlib import Path
from examples import three_loop_vp05_native_packed_continue as native
from examples import three_loop_vp05_priority7_forensics as forensic
from examples import three_loop_vp05_boundary202203 as boundary
b=native.b;n=native.n;c=b.c;gap=forensic.gap
ROOT=n.BASE/"output"/"vp05_parent204_native_transfer49"
FINAL={69:(193050,110983,94559540),196:(193050,117887,238958732),200:(193050,117887,124200715)}
FORENSIC=forensic.ROOT/"report_1795827018021788800.json"
FSHA="001b2b870d0162b23e8c4892e72c9fdc757949f03e5a2b4cd17cbec9af076e3a"
def sec(ex):
    return sum(1<<i for i,v in enumerate(ex) if v>0)
def exact(f,size):
    data=f.read(size)
    if len(data)!=size:raise RuntimeError("Truncated checkpoint")
    return data
class DiskPivots:
    """Index only keys and row offsets; never load whole coefficient matrix."""
    def __init__(self,f,head,deadline):
        f.seek(0);f.readline();f.readline()
        if head["keys"]>10000000:raise RuntimeError("Key cap")
        self.f=f
        self.keys=[int.from_bytes(exact(f,10),"little") for _ in range(head["keys"])]
        if len(set(self.keys))!=len(self.keys):raise RuntimeError("Duplicate key")
        self.index={};total=0;last=-1
        for i in range(head["rank"]):
            if i%1024==0 and time.monotonic()>=deadline:raise TimeoutError("Index budget")
            idx,lead,size=struct.unpack("<III",exact(f,12))
            if not last<idx<head["cursor"] or lead>=len(self.keys) or not 0<size<=100000:raise RuntimeError("Pivot header")
            k=self.keys[lead]
            if k in self.index:raise RuntimeError("Duplicate lead")
            self.index[k]=(f.tell(),size)
            f.seek(8*size,1);total+=size;last=idx
        if total!=head["terms"] or len(f.read(32))!=32 or f.read(1):raise RuntimeError("Pivot framing")
    def row(self,key,p):
        offset,size=self.index[key];self.f.seek(offset)
        ids=struct.unpack("<"+"I"*size,exact(self.f,4*size))
        vals=struct.unpack("<"+"I"*size,exact(self.f,4*size))
        if any(i>=len(self.keys) for i in ids) or any(not 0<v<p for v in vals):raise RuntimeError("Pivot content")
        row={self.keys[i]:v for i,v in zip(ids,vals)}
        if len(row)!=size or max(row)!=key or row.get(key)!=1:raise RuntimeError("Pivot invariant")
        return row
def substitute(raw,piv,p,allowed,deadline,cap=3000000):
    r=dict(raw);ops=steps=0
    while True:
        if time.monotonic()>=deadline:raise TimeoutError("Transfer budget")
        lead=max((k for k in r if k in piv.index and allowed(k)),default=None)
        if lead is None:return r,steps,ops
        row=piv.row(lead,p);ops+=len(row)
        if ops>cap:raise OverflowError("Per-row operation cap")
        factor=r[lead]
        for k,v in row.items():
            val=(r.get(k,0)-factor*v)%p
            if val:r[k]=val
            else:r.pop(k,None)
        steps+=1
        if len(r)>100000:raise OverflowError("Transfer fill cap")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2)
    args=ap.parse_args()
    if not 0<args.hours<=2:ap.error("Time cap")
    start=time.monotonic();deadline=start+3600*args.hours
    if n.sha(FORENSIC)!=FSHA:raise RuntimeError("Forensic SHA")
    record=gap.read(FORENSIC)
    pins={Path(k):v for k,v in record["inputs"].items()};pins[FORENSIC]=FSHA
    if any(n.sha(k)!=v for k,v in pins.items()):raise RuntimeError("Protected SHA")
    forensic.safe.base._no_other_kira()
    for root in (native.ROOT,native.prev.ROOT,b.ROOT,b.a.ROOT,c.ROOT,n.ROOT,native.v.ROOT,native.prev.prev.ROOT):
        if (root/"running.lock").exists():raise RuntimeError("Engine running")
    item=next(i for i in forensic.safe.scope() if i["sector"]==204 and i["seed"]=="r8s6d2")
    if forensic.safe.status(item)[0]!="guard_stopped":raise RuntimeError("Parent status changed")
    targets=[gap.indices(x) for x in item["targets"]]
    if not targets or any(x is None or sec(x)!=204 for x in targets):raise RuntimeError("Parent targets")
    manifest=gap.AUDIT/f"{gap.PREFIX}_candidate_{gap.CANDIDATE_SEED}_closure_manifest.json"
    candidates={gap.indices(x) for x in gap.read(manifest)["candidate_masters"]}
    if None in candidates or len(candidates)!=63 or not set(targets)<=candidates:raise RuntimeError("Candidate scope")
    protected={c.key(x) for x in candidates}
    for sector,expected in FINAL.items():
        path=native.ROOT/f"sec{sector}_s5_p0.bin"
        head,digest=native.header(path)
        meta={**b.meta(sector,5,0),"native_batch":8,"source_sha256":native.SOURCE_SHA[sector]}
        if head["meta"]!=meta or tuple(head[k] for k in ("cursor","rank","terms"))!=expected:raise RuntimeError("Completed checkpoint scope")
        pins[path]=n.sha(path)
        native.v.log("VP05_PARENT204_CHECKPOINT",sector=sector,sha256=pins[path],rows=head["cursor"],rank=head["rank"],terms=head["terms"])
    path=native.ROOT/"sec200_s5_p0.bin";head,_=native.header(path)
    kernel=c.old.build_kernel(c.old.build_family_spec("VP05_full").propagators)
    if c.old.digest(kernel)!=c.PIN:raise RuntimeError("Kernel differs")
    p,z,d=c.old.POINTS[0]
    ev={ij:[(c.old.evaluate(x,p,z),tuple(c.old.evaluate(y,p,z) for y in cs)) for x,cs in entries] for ij,entries in kernel.items()}
    # All actual mandatory seeds; additionally 64 reproducible full-degree boundary seeds.
    r=int(item["effective_seed"].split("s")[0][1:])
    sample=list(itertools.islice((x for x in boundary.envelope(204,r,6,2) if sum(-v for v in x if v<0)==6 and x not in targets),64))
    seeds=[("mandatory",x) for x in targets]+[("boundary_sample",x) for x in sample]
    ROOT.mkdir(exist_ok=True);dest=ROOT/f"run_{time.time_ns()}.jsonl"
    counts=Counter();reason=None
    allowed=lambda k:k not in protected and sec(c.decode(k))==200
    with path.open("rb") as f,dest.open("x",encoding="utf-8") as out:
        def emit(obj):
            out.write(json.dumps(obj,separators=(",",":"))+"\n");out.flush();os.fsync(out.fileno())
        emit({"type":"scope","item":item,"point":[p,z,d],"inputs":{str(k):v for k,v in pins.items()},"seeds":seeds})
        piv=DiskPivots(f,head,deadline)
        try:
            for kind,ex in seeds:
                for (i,j),entries in ev.items():
                    native.host_guard([ROOT,Path(os.environ.get("SystemDrive","C:")+"/")])
                    if time.monotonic()>=deadline:raise TimeoutError("Transfer budget")
                    raw={c.key(k):v%p for k,v in c.old.row(ex,entries,i,j,d).items() if v%p}
                    before=sum(sec(c.decode(k))==200 for k in raw)
                    counts[kind+"_rows"]+=1
                    if not before:continue
                    counts[kind+"_coupled"]+=1
                    try:res,steps,ops=substitute(raw,piv,p,allowed,deadline)
                    except OverflowError as exc:
                        counts[kind+"_capped"]+=1
                        emit({"type":"capped","kind":kind,"seed":ex,"operator":[i,j],"reason":str(exc)});continue
                    after=sum(sec(c.decode(k))==200 for k in res)
                    unresolved=sum(sec(c.decode(k))==200 and k not in protected for k in res)
                    counts[kind+"_reused"]+=bool(steps)
                    counts[kind+"_lower_cleared"]+=unresolved==0
                    emit({"type":"row","kind":kind,"seed":ex,"operator":[i,j],"before_lower":before,"after_lower":after,"unresolved_lower":unresolved,"steps":steps,"operations":ops,"raw_terms":len(raw),"reduced_terms":len(res),"remainder":[[list(c.decode(k)),v] for k,v in sorted(res.items())]})
        except (TimeoutError,RuntimeError) as exc:
            if not str(exc).startswith(("Transfer budget","Host critical commit reserve","Disk reserve guard")):raise
            reason=str(exc)
        if any(n.sha(k)!=v for k,v in pins.items()):raise RuntimeError("Protected input changed")
        summary={"status":"VP05_PARENT204_NATIVE_TRANSFER_NOT_CLOSURE","counts":dict(counts),"mandatory_seeds":len(targets),"sample_seeds":len(sample),"operators":len(ev),"reason":reason,"full_closure_proven":False,"inputs_unchanged":True,"elapsed_s":time.monotonic()-start}
        emit(summary)
    native.v.log(summary["status"],**{k:v for k,v in summary.items() if k!="status"},report=str(dest),sha256=n.sha(dest))
if __name__=="__main__":main()
