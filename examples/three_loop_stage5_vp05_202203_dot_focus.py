"""Rank-only triangular search; deterministic provenance reconstruction deferred."""
import argparse,collections,functools,json,time,os
from examples import three_loop_stage5_vp05_202203_joint_replay as replay
from examples import three_loop_vp05_parent_inverse as inverse
from examples import three_loop_stage5_vp05_202203_parent_affine as prior
s=prior.s;b=s.b;m=s.m;p=s.p;sp=s.sp;cov=s.cov;joint=s.joint
ROOT=prior.ROOT.parent/"vp05_stage5_202203_dot_focus"
SCREEN=ROOT.parent/"vp05_stage5_202203_dot_screen"/"report_1796882450763860600.json"
SCREEN_SHA="ba899ae7f7927b58b946ca885b9cba114f452baff661ede1931d1f4b8897f3be"
BEST=((1,1,0,1,0,0,3,2,0,0,-1,0),(2,0))
NEW_PROBE_CAP=30000000
TOTAL_PROBE_CAP=90000000
DOT=ROOT.parent/"vp05_stage5_202203_dot_preflight"/"report_1796880201360745000.json"
DOT_SHA="fbbdcee7664fe5aba9dc83640c3cf5eb5f27d890e40f3b42a21f58c25fbfba87"
SHELL=ROOT.parent/"vp05_stage5_202203_shell"/"report_1796878117006650100.json"
SHELL_SHA="5d64d7ab55a5dcce071864728e5bbbb9ac478f33c35b8115c534318ab9dd23c6"
PREVIOUS=prior.ROOT.parent/"vp05_stage5_202203_rank_expand"
PREVIOUS_REPORT=PREVIOUS/"report_1796873971043426000.json"
PREVIOUS_SHA="4675d2e92dbd43295793ddfafdbef5007b352c596ce357af909b545fad8559ff"
INITIAL_CHECKPOINT=PREVIOUS/"checkpoint_1796872407937291400.json"
INITIAL_SHA="809090fe57da51e5293ad7849c037db9720f48c9b3ead627e20c1bb308652c8d"
ELIM_CAP=6000000
PROBE_CAP=60000000
AUX_TOTAL_CAP=1000000
GIB=1024**3
PROCESS_CAP=2*GIB
COMMIT_RESERVE=2*GIB
BASELINE=replay.ROOT/"report_1796818803634608500.json"
BASELINE_SHA="132d545113286c1c286439acb98c80ce3ed47f9a2c45ccd94608b26a565e5e7e"
SOURCE=prior.ROOT/"report_1796816194363796400.json"
SHA="75ca481ec795362dfaa36de71e962c7f04fd0b3e4e7c3f369824ee78c15dca7f"
class Cap(RuntimeError):pass
class Engine(p.Echelon):
    def __init__(self,*args):
        super().__init__(*args);self.max_fill=0;self.probe_ops=0;self.probing=False;self.memory_at=0
    def telemetry(self):
        return {"ops":self.ops,"probe_ops":self.probe_ops,"terms":self.terms,"rank":len(self.piv),"max_fill":self.max_fill,"candidate_relations":self.candidate_relations}
    def guard(self,row):
        self.max_fill=max(self.max_fill,len(row))
        exceeded=[k for k,v,limit in (("probe_ops",self.probe_ops,getattr(self,"probe_limit",PROBE_CAP)),("ops",self.ops,ELIM_CAP),("terms",self.terms,p.MAX_TERMS),("fill",len(row),p.MAX_FILL)) if v>limit]
        if exceeded:raise Cap(",".join(exceeded))
        if time.monotonic()>=self.deadline:raise TimeoutError("Parent modular budget")
        counter=self.probe_ops+self.ops
        if counter>=self.memory_at:
            b.f.e.b.a.memory()
            self.memory_at=counter+1024
            if getattr(self,"expanded_guard",False):check_host()
    def subtract(self,row,pivot,c):
        for k,v in pivot.items():
            val=(row.get(k,0)-c*v)%self.p
            if val:row[k]=val
            else:row.pop(k,None)
        if self.probing:self.probe_ops+=len(pivot)
        else:self.ops+=len(pivot)
        self.guard(row)
    def probe(self,row):
        self.probing=True
        try:return inverse.normal(row,self)
        finally:self.probing=False
@functools.lru_cache(maxsize=1)
def windows_counters():
    if os.name!="nt":raise Cap("windows_host_required")
    import ctypes
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_=[("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in ("PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage","QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
    class Perf(ctypes.Structure):
        _fields_=[("cb",wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in ("CommitTotal","CommitLimit","CommitPeak","PhysicalTotal","PhysicalAvailable","SystemCache","KernelTotal","KernelPaged","KernelNonpaged","PageSize")]+[(k,wintypes.DWORD) for k in ("HandleCount","ProcessCount","ThreadCount")]
    proc=ctypes.windll.kernel32.GetCurrentProcess;proc.restype=wintypes.HANDLE
    get=ctypes.windll.psapi.GetProcessMemoryInfo
    get.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD];get.restype=wintypes.BOOL
    perf=ctypes.windll.psapi.GetPerformanceInfo
    perf.argtypes=[ctypes.POINTER(Perf),wintypes.DWORD];perf.restype=wintypes.BOOL
    c=Counters();c.cb=ctypes.sizeof(c);q=Perf();q.cb=ctypes.sizeof(q)
    handle=proc()
    def sample():
        if not get(handle,ctypes.byref(c),c.cb) or not perf(ctypes.byref(q),q.cb):raise Cap("host_memory_unavailable")
        return {"working_set_bytes":c.WorkingSetSize,"peak_working_set_bytes":c.PeakWorkingSetSize,"private_commit_bytes":c.PagefileUsage,"peak_private_commit_bytes":c.PeakPagefileUsage,"system_commit_bytes":q.CommitTotal*q.PageSize,"system_commit_limit_bytes":q.CommitLimit*q.PageSize,"system_commit_available_bytes":(q.CommitLimit-q.CommitTotal)*q.PageSize,"physical_available_bytes":q.PhysicalAvailable*q.PageSize}
    return sample
def host_sample():
    return windows_counters()()
def memory_sample():
    try:return host_sample()
    except Cap as exc:return {"unavailable":str(exc)}
def enforce_host(v):
    if "private_commit_bytes" not in v or "working_set_bytes" not in v or "system_commit_available_bytes" not in v:raise Cap("host_memory_unavailable")
    if max(v["private_commit_bytes"],v["working_set_bytes"])>=PROCESS_CAP:raise Cap("process_memory")
    if v["system_commit_available_bytes"]<COMMIT_RESERVE:raise Cap("host_commit_reserve")
def check_host():
    v=host_sample();enforce_host(v);return v

def mandatory_inventory(boundary,candidates,rules,checks):
    gaps=boundary["s_remaining"]
    b.v.require(len(gaps)==14 and len({x["sector"] for x in gaps})==14,"S gap scope")
    out=[]
    for x in gaps:
        sec=x["sector"];keys={tuple(k) for k in x["candidate_targets"]}
        b.v.require(x["seed"]=="r8s6d2" and keys=={k for k in candidates if cov.sector(k)==sec},"S mandatory membership")
        known={k for k in rules if cov.sector(k)==sec}
        diag=[[q for q in point if cov.sector(tuple(q["target"]))==sec] for point in checks]
        out.append({"sector":sec,"mandatory_targets":[list(k) for k in sorted(keys)],"mandatory_count":len(keys),"integrated_rule_keys":len(known),"noncandidate_rule_keys":len(known-candidates),"diagnostic_count":[len(d) for d in diag],"candidate_only_count":[sum(q["candidate_only"] for q in d) for d in diag],"retention_proven":False})
    return out

class Auxiliary:
    """Same triangular ordering as DAG implementation, no provenance vectors."""
    def __init__(self,engine,residuals,candidates,upper):
        self.e=engine;self.residuals=set(residuals);self.candidates=set(candidates);self.upper=set(upper)
        self.piv={};self.terms=0;self.relations=[]
    def insert(self,normal,index):
        row=dict(normal);e=self.e;prime=e.p
        while row:
            e.guard(row)
            if self.terms+len(row)+e.terms>AUX_TOTAL_CAP:raise Cap("rank_working_terms")
            nuisance=set(row)-self.residuals-self.candidates
            residual=set(row)&self.residuals
            upper=residual&self.upper
            lead=max(nuisance or upper or residual) if nuisance or residual else None
            if lead in self.piv:
                pr=self.piv[lead];c=row[lead]
                for k,v in pr.items():
                    val=(row.get(k,0)-c*v)%prime
                    if val:row[k]=val
                    else:row.pop(k,None)
                e.probe_ops+=len(pr)
                continue
            scale=pow(row[lead],-1,prime) if lead is not None else 1
            row={k:v*scale%prime for k,v in row.items()}
            self.terms+=len(row)
            if lead is not None:self.piv[lead]=row
            if not nuisance:
                kind="upper_relation" if upper else "lower_relation" if residual else "candidate_relation"
                self.relations.append({"kind":kind,"row":row,"source_index":index})
            return
    def stats(self):
        return {"rank":len(self.piv),"terms":self.terms,"row_terms":self.terms,"dag_terms":0,
                "upper_rank":sum(r["kind"]=="upper_relation" for r in self.relations),
                "lower_rank":sum(r["kind"]=="lower_relation" for r in self.relations),
                "candidate_relations":sum(r["kind"]=="candidate_relation" for r in self.relations)}
def replay_recipe(rel,point):
    return {"kind":rel["kind"],"point":list(point),"source_index":rel["source_index"],
            "row":[[list(k),v] for k,v in sorted(rel["row"].items())],"proof":False}

def frontier_weights(normals,residuals,candidates):
    # Nuisance columns linked to residuals at both sample points.
    hits=[set(r)&set(residuals) for r in normals]
    if not all(hits):return {}
    common=set(normals[0])&set(normals[1])-set(residuals)-set(candidates)
    return {k:sum(residuals[j] for j in hits[0])+sum(residuals[j] for j in hits[1]) for k in common}

def inverse_proposals(frontier,kernel,seen,sector,scope):
    proposals=collections.defaultdict(int)
    for target,weight in sorted(frontier.items()):
        if cov.sector(target)!=sector:continue
        for k,ijs in inverse.inverse_seeds(target,kernel).items():
            if cov.sector(k)!=sector or not scope(k,8,6,2):continue
            for ij in ijs:
                if (k,ij) not in seen:proposals[k,ij]+=weight
    return sorted(proposals,key=lambda x:(-proposals[x],sum(abs(v) for v in x[0]),x))

def shell_proposals(frontier,kernel,seen,sector,scope,axis):
    bounds={"r":(9,6,2),"s":(8,7,2)}[axis]
    proposals=collections.defaultdict(int)
    for target,weight in sorted(frontier.items()):
        if cov.sector(target)!=sector:continue
        for k,ijs in inverse.inverse_seeds(target,kernel).items():
            if cov.sector(k)!=sector or not scope(k,*bounds) or scope(k,8,6,2):continue
            for ij in ijs:
                if (k,ij) not in seen:proposals[k,ij]+=weight
    return sorted(proposals,key=lambda x:(-proposals[x],sum(abs(v) for v in x[0]),x))
def cancellation_score(normals,aux,residuals,candidates):
    # Score actual main-normal forms at both points, not raw IBP occurrence.
    scores=[]
    for row,a in zip(normals,aux):
        nuisance=set(row)-set(residuals)-candidates
        known=nuisance&set(a.piv)
        fresh=nuisance-known
        scores.append((len(fresh),-len(known),-len(set(row)&set(residuals)),len(row)))
    return (max(x[0] for x in scores),sum(x[0] for x in scores),sum(x[1] for x in scores),sum(x[2] for x in scores),sum(x[3] for x in scores))
def dependency_inventory(checks,candidates):
    out=[]
    for point_checks in checks:
        by_target=[]
        for item in point_checks:
            if cov.sector(tuple(item["target"]))!=203:continue
            deps=collections.Counter(cov.sector(tuple(k)) for k,v in item["remainder"] if v and tuple(k) not in candidates)
            by_target.append({"target":item["target"],"residual_sectors":dict(sorted((str(k),v) for k,v in deps.items()))})
        out.append(by_target)
    return out

def validate_sources(saved,kernel):
    b.v.require(len(saved)==5460,"Source count")
    seen=set();out=[]
    for i,ref in enumerate(saved):
        k=tuple(ref["seed"]);ij=tuple(ref["operator"])
        b.v.require(ref["index"]==i and ij in kernel and cov.sector(k)&203==cov.sector(k) and p.q.scope(k,8,6,2) and (k,ij) not in seen,"Source scope")
        seen.add((k,ij));out.append((k,ij))
    return out
def evaluate(engine,targets,reduce,point,candidates):
    result=[]
    for k in targets:
        row={}
        for j,c in p.field_row(reduce(k),point).items():
            for h,v in engine.target(j)["remainder"]:
                h=tuple(h);row[h]=(row.get(h,0)+c*v)%point[0]
        row={h:v for h,v in row.items() if v}
        result.append({"target":list(k),"candidate_only":set(row)<=candidates,"remainder":[[list(h),v] for h,v in sorted(row.items())]})
    return result
def auxiliary_normal(row,a):
    """Read-only reduction by auxiliary pivots in their insertion ordering."""
    cur=dict(row);free={};e=a.e
    while cur:
        e.guard(cur)
        if a.terms+len(cur)+len(free)+e.terms>AUX_TOTAL_CAP:raise Cap("dot_screen_terms")
        nuisance=set(cur)-a.residuals-a.candidates
        residual=set(cur)&a.residuals
        upper=residual&a.upper
        lead=max(nuisance or upper or residual) if nuisance or residual else None
        if lead is None:
            free.update(cur);break
        if lead not in a.piv:
            free[lead]=cur.pop(lead);continue
        pr=a.piv[lead];coef=cur[lead]
        for k,v in pr.items():
            val=(cur.get(k,0)-coef*v)%e.p
            if val:cur[k]=val
            else:cur.pop(k,None)
        e.probe_ops+=len(pr)
    e.guard(free)
    return free

def screen_score(rows,count,candidates):
    fresh=[len(set(row)-set(count)-candidates) for row in rows]
    common=set(rows[0])&set(rows[1])&set(count)
    return (max(fresh),sum(fresh),-sum(count[k] for k in common),sum(map(len,rows)))

def run(args):
    start=time.monotonic();deadline=start+args.seconds-60
    pins={str(SOURCE):SHA,str(BASELINE):BASELINE_SHA,str(PREVIOUS_REPORT):PREVIOUS_SHA,str(INITIAL_CHECKPOINT):INITIAL_SHA};b.r.check_pins(pins)
    previous=b.v.load(PREVIOUS_REPORT);initial_checkpoint=b.v.load(INITIAL_CHECKPOINT)
    pins.update({str(DOT):DOT_SHA,str(SHELL):SHELL_SHA,str(SCREEN):SCREEN_SHA});b.r.check_pins(pins)
    screen=b.v.load(SCREEN)
    b.v.require(screen["status"]=="VP05_STAGE5_DOT_SCREEN_NOT_RETENTION" and screen["stop"]=="modular_cap:probe_ops" and len(screen["screen_records"])==408 and not screen["insertion_records"] and screen["paired_prefix"]==7866 and screen["attempted_ref"] is None,"Partial screen scope")
    best=min(screen["screen_records"],key=lambda r:(r["score"],r["seed"],r["operator"]))
    b.v.require((tuple(best["seed"]),tuple(best["operator"]))==BEST and best["score"]==[2,4,-572,40] and best["fresh_nuisance"]==[2,2],"Best ref scope")
    pins.update(screen["evidence"]);pins[str(SCREEN)]=SCREEN_SHA
    dot=b.v.load(DOT);shell=b.v.load(SHELL)
    b.v.require(dot["status"]=="VP05_DOT_PREFLIGHT_NOT_RETENTION" and dot["search_ready"] and dot["evidence"][str(SHELL)]==SHELL_SHA,"Dot preflight scope")
    b.v.require(shell["status"]=="VP05_STAGE5_SHELL_NOT_RETENTION" and shell["paired_prefix"]==7866 and shell["attempted_ref"] is None and shell["unfinished_pool"]==previous["unfinished_pool"] and shell["unfinished_auxiliary"]==previous["unfinished_auxiliary"],"Shell replay scope")
    pins.update(dot["evidence"]);pins[str(DOT)]=DOT_SHA;pins[str(SHELL)]=SHELL_SHA
    b.r.check_pins(pins)
    b.v.require(previous["stop"]=="round_limit" and previous["direct_complete"] and len(previous["extra_sources"])==461 and initial_checkpoint["extra_sources"]==previous["extra_sources"] and initial_checkpoint["checks"]==previous["final_checks"] and previous["rounds"][-1]["sha256"]==INITIAL_SHA,"Prior expanded scope")
    pins.update(previous["evidence"]);pins[str(PREVIOUS_REPORT)]=PREVIOUS_SHA;pins[str(INITIAL_CHECKPOINT)]=INITIAL_SHA
    baseline=b.v.load(BASELINE)
    b.v.require(baseline["completed_rows"]==5460 and baseline["stop"] is None,"Baseline scope")
    pins.update(baseline["evidence"]);pins[str(BASELINE)]=BASELINE_SHA
    report=b.v.load(SOURCE);pins.update(report["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(report["status"]=="VP05_STAGE5_PARENT_AFFINE_NOT_RETENTION" and report["integrated_rule_count"]==139 and not report["new_rules"] and not report["budget_stop"],"Source scope")
    boundary=b.v.load(s.lower.SOURCE)
    b.v.require(pins.get(str(s.lower.SOURCE))==s.lower.SHA,"Boundary pin")
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidate scope")
    rules={tuple(k):s.lower.decode(v) for k,v in report["integrated_rules"]}
    b.v.require(len(rules)==139 and all(set(v)<=candidates for v in rules.values()),"Rule scope")
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    checkpoint=joint.ROOT/"round03.json"
    b.v.require(str(checkpoint) in pins,"Round03 pin")
    saved=b.v.load(checkpoint)
    b.v.require(saved["source_sha256"]==joint.SHA and saved["stats"]["round"]==3 and saved["stats"]["rows"]==5460 and saved["stats"]["dynamic_rules"]==1796,"Round03 scope")
    sources=validate_sources(saved["sources"],kernel)
    verified={}
    protected=set(sources)|{(tuple(k),tuple(ij)) for field in ("extra_sources","unfinished_pool") for k,ij in shell[field]}
    residual_keys={tuple(k) for k,v in shell["remaining"]}
    b.v.require(len(protected)==13787 and len(residual_keys)==22,"Protected scope")
    for lane in dot["lanes"]:
        sec=lane["sector"]
        b.v.require(sec in (202,203) and lane["axis"]=="d" and len(lane["verified"])==256,"Dot lane")
        for rec in lane["verified"]:
            check_host()
            if time.monotonic()>=deadline:raise TimeoutError("Dot validation budget")
            k=tuple(rec["seed"]);ij=tuple(rec["operator"]);ref=(k,ij)
            b.v.require(ref not in verified and ref not in protected and ij in kernel and cov.sector(k)==sec and p.q.scope(k,8,6,3) and not p.q.scope(k,8,6,2),"Dot source scope")
            raw=p.q.exact_row(k,kernel[ij],*ij)
            b.v.require(p.encode(raw)==rec["raw"],"Dot exact raw mismatch")
            hits={tuple(x) for x in rec["hits"]}
            common=hits&set.intersection(*(set(p.field_row(raw,pt)) for pt in p.old.POINTS))
            b.v.require(hits<=set(raw) and common=={tuple(x) for x in rec["common_hits"]} and common&residual_keys=={tuple(x) for x in rec["residual_hits"]},"Dot hit mismatch")
            verified[ref]=rec
    b.v.require(len(verified)==512 and sum(bool(r["residual_hits"]) for r in verified.values())==133,"Dot inventory")
    print("VP05_DOT_SCREEN_INPUT",json.dumps({"verified":512,"direct_residual":133}),flush=True)
    targets=[tuple(x["target"]) for x in report["final_checks"][0]]
    b.v.require(len(set(targets))==64 and targets==[tuple(x["target"]) for x in report["final_checks"][1]] and targets==[tuple(x["target"]) for x in saved["checks"][0]],"Target scope")
    b.v.require([cov.sector(k) for k in targets]==[202]*32+[203]*32,"Target sectors")
    before=joint.count_residuals(report["final_checks"],candidates)
    b.v.require(collections.Counter(cov.sector(k) for k in before)=={202:16,203:15},"Residual scope")
    momenta=[b.f.a.momentum(x) for x in props]
    matrix=sp.Matrix([[v.coeff(x) for x in m.old.MOM[:3]] for v in momenta])
    masses=[x.mass for x in props]
    geometry={sec:joint.classify(matrix,masses,sec) for sec in range(204) if sec&203==sec}
    reducers={};dynamic={}
    @functools.lru_cache(maxsize=8192)
    def reduce(k):
        if k in rules:return rules[k]
        if k in candidates:return {k:sp.S.One}
        sec=cov.sector(k);tag=geometry.get(sec,"other")
        if tag=="zero":out={}
        elif tag=="factorized" and sum(-x for x in k if x<0)<=b.f.MAX_DEGREE and sum(max(x-1,0) for x in k)<=b.f.MAX_DOTS:
            if sec not in reducers:
                active=[i for i in range(12) if sec&(1<<i)]
                if abs(matrix[active,:].det())!=1:return {k:sp.S.One}
                rd=b.f.Reducer(props,sec,deadline);b.a.begin_seed(rd)
                b.v.require(rd.reduce(b.f.scalar(sec))==1,"Factorized scalar normalization")
                reducers[sec]=rd
            rd=reducers[sec];b.a.begin_seed(rd);v=sp.cancel(rd.reduce(k));out={m.MASTER:v} if v else {}
        else:return {k:sp.S.One}
        dynamic[k]=out;return out
    def substitute(raw):
        out={}
        for k,c in raw.items():
            for j,v in reduce(k).items():out[j]=out.get(j,0)+c*v
        return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0}
    engines=[Engine(pt[0],candidates,deadline) for pt in p.old.POINTS]
    screen_records=[];insertion_records=[];focus_record={};search_budget=[];completed=0;stop=None;checks=None;rounds=[];extra=[];seen=set(sources);probed=set();resume_checks=None;sweeps=[];pool=[];aux=[];frontier=collections.Counter();dependency=[];direct_complete=False;direct_stats={};focus={};memory=[];paired_prefix=0;attempted_ref=None;mandatory=[]
    ROOT.mkdir(exist_ok=True)
    path=INITIAL_CHECKPOINT
    expected=INITIAL_SHA
    b.v.require(b.v.digest(path)==expected,"Resume pin")
    saved_resume=b.v.load(path)
    b.v.require(saved_resume["baseline_sha256"]==BASELINE_SHA,"Resume baseline")
    pins[str(path)]=expected
    extra=[(tuple(k),tuple(ij)) for k,ij in saved_resume["extra_sources"]]
    resume_checks=saved_resume["checks"]
    b.v.require(extra[:461]==[(tuple(k),tuple(ij)) for k,ij in previous["extra_sources"]] and len(set(extra))==len(extra) and not set(extra)&seen and all(ij in kernel and cov.sector(k) in (202,203) and p.q.scope(k,8,6,2) for k,ij in extra),"Resume scope")
    def add(k,ij):
        row=substitute(p.q.exact_row(k,kernel[ij],*ij))
        for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(row,pt))
    def evaluate_all():
        return [evaluate(e,targets,reduce,pt,candidates) for e,pt in zip(engines,p.old.POINTS)]
    def record(rid,stats):
        ch=evaluate_all();cnt=joint.count_residuals(ch,candidates)
        item={"round":rid,"extra_rows":len(extra),"residuals":len(cnt),"residual_occurrences":sum(cnt.values()),"residual_sectors":dict(collections.Counter(str(cov.sector(k)) for k in cnt)),"ready":[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(ch[0][i:i+32],ch[1][i:i+32])) for i in (0,32)],"telemetry":[e.telemetry() for e in engines],**stats}
        path=ROOT/f"checkpoint_{time.time_ns()}.json"
        cov.save_report(path,{"baseline_sha256":BASELINE_SHA,"extra_sources":[[list(k),list(ij)] for k,ij in extra],"stats":item,"checks":ch})
        item["checkpoint"]=str(path);item["sha256"]=b.v.digest(path)
        rounds.append(item);print("VP05_SHELL_ROUND",json.dumps(item),flush=True)
        return ch,cnt
    try:
        for k,ij in sources:
            if time.monotonic()>=deadline:raise TimeoutError("Replay budget")
            row=substitute(p.q.exact_row(k,kernel[ij],*ij))
            for e,pt in zip(engines,p.old.POINTS):e.insert(p.field_row(row,pt))
            completed+=1
            if completed%500==0:print("VP05_JOINT_REPLAY_PROGRESS",json.dumps({"rows":completed,"telemetry":[e.telemetry() for e in engines]}),flush=True)
        initial=evaluate_all()
        b.v.require(initial==baseline["final_checks"],"Baseline replay mismatch")
        for k,ij in extra:add(k,ij);seen.add((k,ij))
        b.v.require(evaluate_all()==resume_checks,"Resume diagnostic replay mismatch")
        checks,count=record(0,{"replayed":True})
        b.v.require(set(count)==residual_keys and len(count)==22 and sum(count.values())==636 and len(extra)==461 and all(len(e.piv)==4766 and not e.candidate_relations for e in engines),"Initial diagnostic scope")
        mandatory=mandatory_inventory(boundary,candidates,rules,checks)
        print("VP05_SHELL_MANDATORY",json.dumps(mandatory),flush=True)
        dependency=dependency_inventory(checks,candidates)
        print("VP05_SHELL_DEPENDENCY",json.dumps(dependency),flush=True)
        focus={k:v for k,v in count.items() if cov.sector(k)==203}
        b.v.require(len(focus)==15,"Sector203 residual scope")
        pool=[];aux=[Auxiliary(e,count,candidates,focus) for e in engines]
        pinned=[(tuple(k),tuple(ij)) for k,ij in previous["unfinished_pool"]]
        b.v.require(len(pinned)==len(set(pinned))==7866 and not set(pinned)&seen and all(ij in kernel and cov.sector(k) in (202,203) and p.q.scope(k,8,6,2) for k,ij in pinned),"Pinned pool scope")
        b.v.require(previous["paired_prefix"]==7866 and previous["attempted_ref"] is None,"Prior paired prefix scope")
        frontier.update({tuple(k):v for k,v in previous["frontier"]})
        b.v.require(len(frontier)==4411,"Frontier scope")
        def sample(phase):
            item={"phase":phase,"pool":len(pool),**check_host()};memory.append(item)
            print("VP05_RANK_MEMORY",json.dumps(item),flush=True)
        sample("main_replayed")
        for e in engines:e.expanded_guard=True
        def probe_one(k,ij):
            nonlocal paired_prefix,attempted_ref
            attempted_ref=[list(k),list(ij)]
            check_host()
            if time.monotonic()>=deadline:raise TimeoutError("Triangular probe budget")
            raw=p.q.exact_row(k,kernel[ij],*ij)
            normals=[e.probe(p.field_row(substitute(raw),pt)) for pt,e in zip(p.old.POINTS,engines)]
            probed.add((k,ij))
            if not any(normals):
                attempted_ref=None;return
            i=len(pool);pool.append((k,ij))
            for a,normal in zip(aux,normals):a.insert(normal,i)
            paired_prefix=len(pool)
            attempted_ref=None
        def found():
            if any(a.stats()["candidate_relations"] for a in aux):return "candidate_relation_review"
            if all(a.stats()["upper_rank"] for a in aux):return "upper_witness_found"
            if all(a.stats()["lower_rank"] for a in aux):return "lower_witness_found"
            return None
        # The previous DAG guard stopped during the last attempted row.
        # Compare the committed prefix, then retry the uncommitted row.
        for k,ij in pinned:
            probe_one(k,ij)
            if len(probed)%256==0:
                sample("pinned_replay")
                print("VP05_SHELL_REPLAY",json.dumps({"visited":len(probed),"pool":len(pool),"auxiliary":[a.stats() for a in aux]}),flush=True)
            stop=found()
            if stop:break
        if not stop:
            b.v.require(len(probed)==paired_prefix==len(pool)==7866,"Committed prefix scope")
            b.v.require([a.stats() for a in aux]==previous["unfinished_auxiliary"],"Committed prefix replay mismatch")
            print("VP05_SHELL_PREFIX_VERIFIED",json.dumps({"rows":7866,"auxiliary":[a.stats() for a in aux]}),flush=True)
        direct_complete=len(probed)==len(pinned) and paired_prefix==len(pool)
        sample("pinned_end")
        direct_stats={"visited":len(probed),"expected":len(pinned),"pool":len(pool),"auxiliary":[a.stats() for a in aux]}
        print("VP05_SHELL_REPLAY_SUMMARY",json.dumps(direct_stats),flush=True)
        if not stop:
            # Preserve replay counters and enforce an independent bounded new-work budget.
            for e in engines:
                e.probe_limit=min(TOTAL_PROBE_CAP,e.probe_ops+NEW_PROBE_CAP)
                search_budget.append({"replay_ops":e.probe_ops,"limit":e.probe_limit})
            def normal_pair(ref):
                check_host()
                if time.monotonic()>=deadline:raise TimeoutError("Dot focus budget")
                k,ij=ref
                row=substitute(p.q.exact_row(k,kernel[ij],*ij))
                normals=[e.probe(p.field_row(row,pt)) for e,pt in zip(engines,p.old.POINTS)]
                reduced=[auxiliary_normal(n,a) for n,a in zip(normals,aux)]
                return normals,reduced
            def encode_mod(row):
                return [[list(k),v] for k,v in sorted(row.items())]
            normals,reduced=normal_pair(BEST)
            nuisance=[set(n)-set(count)-candidates for n in reduced]
            b.v.require(list(screen_score(reduced,count,candidates))==best["score"] and [len(n) for n in nuisance]==[2,2],"Best score replay")
            focus_record.update({"ref":[list(BEST[0]),list(BEST[1])],"normal":[encode_mod(n) for n in reduced],"nuisance":[[list(k) for k in sorted(n)] for n in nuisance],"same_nuisance":nuisance[0]==nuisance[1]})
            print("VP05_DOT_FOCUS_TARGET",json.dumps(focus_record),flush=True)
            # Inverse refs from the actual nuisance keys, not from raw residuals.
            proposals=collections.defaultdict(set)
            for target in sorted(set.union(*nuisance)):
                check_host()
                for k,ijs in inverse.inverse_seeds(target,kernel).items():
                    if cov.sector(k) not in (202,203) or not p.q.scope(k,8,6,3):continue
                    for ij in ijs:
                        if (k,ij) not in protected and (k,ij)!=BEST:
                            proposals[k,ij].add(target)
            order=sorted(proposals,key=lambda ref:(-len(proposals[ref]),sum(abs(x) for x in ref[0]),ref))
            focus_record["proposals"]=len(order)
            print("VP05_DOT_FOCUS_PROPOSALS",json.dumps({"count":len(order)}),flush=True)
            # Insert best immediately; then assess candidates against its new pivot.
            probe_one(*BEST)
            insertion_records.append({"seed":list(BEST[0]),"operator":list(BEST[1]),"after":[a.stats() for a in aux]})
            stop=found()
            for ref in order[:args.probes]:
                if stop:break
                k,ij=ref
                raw=p.q.exact_row(k,kernel[ij],*ij)
                if not set(raw)&proposals[ref]:continue
                normals,reduced=normal_pair(ref)
                fresh=[set(n)-set(count)-candidates for n in reduced]
                common=set(reduced[0])&set(reduced[1])&set(count)
                linked=[len(set(n)&t) for n,t in zip(reduced,nuisance)]
                rec={"seed":list(k),"operator":list(ij),"fresh":[len(n) for n in fresh],"linked":linked,"common_residuals":[list(k) for k in sorted(common)],"terms":[len(n) for n in reduced]}
                screen_records.append(rec)
                # Only add rows involving surviving focus columns or a direct witness,
                # with bounded new nuisance growth.
                if all(reduced) and all(len(n)<=2 for n in fresh) and (all(linked) or (not any(fresh) and common)):
                    probe_one(*ref)
                    insertion_records.append({"seed":list(k),"operator":list(ij),"after":[a.stats() for a in aux]})
                    stop=found()
                if len(screen_records)%16==0:
                    print("VP05_DOT_FOCUS_PROGRESS",json.dumps({"screened":len(screen_records),"inserted":len(insertion_records),"auxiliary":[a.stats() for a in aux]}),flush=True)
            if not stop:stop="focus_probe_limit" if len(order)>args.probes else "focus_candidates_exhausted"
            sample("focus_end")

    except Cap as exc:stop="modular_cap:"+str(exc)
    except TimeoutError:stop="time_budget"
    remaining=joint.count_residuals(checks,candidates) if checks is not None else None
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)] if checks is not None else None
    if stop is None and checks is not None and count and not any(e.candidate_relations for e in engines):stop="round_limit"
    # Preserve ordered sources and deterministic row ordering. No certificate
    # is claimed until a later trace-producing replay matches these rows.
    witnesses=[[replay_recipe(r,pt) for r in a.relations] for a,pt in zip(aux,p.old.POINTS)]
    memory.append({"phase":"final","pool":len(pool),**memory_sample()})
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_DOT_FOCUS_NOT_RETENTION","baseline_sha256":BASELINE_SHA,"rounds":rounds,"sweeps":sweeps,"dependency_inventory":dependency,"direct_complete":direct_complete,"direct_stats":direct_stats,"frontier":[[list(k),v] for k,v in sorted(frontier.items())],"unfinished_pool":[[list(k),list(ij)] for k,ij in pool],"unfinished_auxiliary":[a.stats() for a in aux],"unfinished_witnesses":witnesses,"witness_encoding":"rank_only_replay_recipe_v1","pivot_order":"nuisance_then_upper_then_lower_lexmax","paired_prefix":paired_prefix,"attempted_ref":attempted_ref,"memory_samples":memory,"mandatory_s_inventory":mandatory,"aux_total_cap":AUX_TOTAL_CAP,"process_cap_bytes":PROCESS_CAP,"system_commit_reserve_bytes":COMMIT_RESERVE,"shell_mode":"pinned_d3_focus","focus_record":focus_record,"search_budget":search_budget,"screen_sha256":SCREEN_SHA,"screen_records":screen_records,"insertion_records":insertion_records,"dot_preflight_sha256":DOT_SHA,"provenance_verified":False,"extra_sources":[[list(k),list(ij)] for k,ij in extra],"checks_from_last_completed_round":True,"completed_rows":completed,"expected_rows":5460,"stop":stop,"telemetry":[e.telemetry() for e in engines],"ready":ready,"remaining":[[list(k),v] for k,v in sorted(remaining.items())] if remaining is not None else None,"final_checks":checks,"sources":saved["sources"],"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())],"integrated_rule_count":139,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_DOT_FOCUS_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"rows":completed,"stop":stop,"ready":ready,"residuals":len(remaining) if remaining is not None else None,"telemetry":payload["telemetry"],"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        ap=argparse.ArgumentParser();ap.add_argument("--seconds",type=int,default=3600);ap.add_argument("--rounds",type=int,default=20);ap.add_argument("--probes",type=int,default=256);ap.add_argument("--frontier",type=int,default=64);args=ap.parse_args()
        b.v.require(300<=args.seconds<=3600 and 1<=args.rounds<=20 and 1<=args.probes<=256 and 1<=args.frontier<=128,"Arguments")
        run(args)
if __name__=="__main__":main()
