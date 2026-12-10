"""Restore symmetry baseline and screen inverse IBP rows by quotient cancellation."""
import argparse,collections,functools,json,time,os
from examples import three_loop_stage5_vp05_202203_joint_replay as replay
from examples import three_loop_vp05_parent_inverse as inverse
from examples import three_loop_stage5_vp05_202203_parent_affine as prior
s=prior.s;b=s.b;m=s.m;p=s.p;sp=s.sp;cov=s.cov;joint=s.joint
from examples import three_loop_vp05_modular_snapshot as snap
ROOT=prior.ROOT.parent/"vp05_stage5_202203_nuisance_remaining"
FRONTIER=ROOT.parent/"vp05_stage5_202203_d4_frontier"/"report_1796894221897358400.json"
FRONTIER_SHA="fb3b3c5933395f6815d4ea70a849dbda2876ca37b76898264210a2d148e29af0"
UPDATED=FRONTIER.parent/"pivots_1796894215516851500.json"
UPDATED_SHA="6a6b1727198b5e0cdb320ab1d2bbe82c22b11e9b82e4cb988b64c2939a2f0748"
JOINT_REPORT=ROOT.parent/"vp05_stage5_202203_d4_joint"/"report_1796892248614352500.json"
JOINT_SHA="4e1090437aa2be8237e29e80923a4600e220fd62142ed52cb66133b375955a08"
RECEIPT=ROOT.parent/"vp05_stage5_202203_snapshot"/"report_1796890471719132400.json"
RECEIPT_SHA="6b0d26fcc5f97d6a620fd637aeed8894feefb4b77548c4ce89ab90a0385a9497"
CACHE=RECEIPT.parent/"pivots_1796890458633653700.json"
CACHE_SHA="c3b46ce4b3a609a8ed3c806595aea2302bb1d74ac334298689a63559eac7c065"
FOCUS=ROOT.parent/"vp05_stage5_202203_dot_focus"/"report_1796884660528663400.json"
FOCUS_SHA="10c9c74058a2ffbf332d5318ab533c5e35ac0128709997e0327bdb5d8378647a"
D4=ROOT.parent/"vp05_stage5_202203_d4_preflight"/"report_1796886248389249000.json"
D4_SHA="bcfc2188292e4d879057dab5ac86f6681b7fdc8539247c3a3eac3c813ddf1976"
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
Cap=snap.f.Cap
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
# Use exactly the same ctypes sampler and Structure classes as the codec.
# Loading a second copy of the Windows API signatures on windll is unsafe.
windows_counters=snap.f.windows_counters
host_sample=snap.f.host_sample
memory_sample=snap.f.memory_sample
enforce_host=snap.f.enforce_host
check_host=snap.f.check_host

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
    check_host()
    snap.f.check_host()
    check_host()
    print("VP05_SNAPSHOT_SHARED_HOST_GUARD_PASS",flush=True)
    pins={str(SOURCE):SHA,str(BASELINE):BASELINE_SHA,str(PREVIOUS_REPORT):PREVIOUS_SHA,str(INITIAL_CHECKPOINT):INITIAL_SHA};b.r.check_pins(pins)
    previous=b.v.load(PREVIOUS_REPORT);initial_checkpoint=b.v.load(INITIAL_CHECKPOINT)
    pins.update({str(FOCUS):FOCUS_SHA,str(D4):D4_SHA});b.r.check_pins(pins)
    focus_saved=b.v.load(FOCUS);d4=b.v.load(D4)
    b.v.require(focus_saved["status"]=="VP05_STAGE5_DOT_FOCUS_NOT_RETENTION" and focus_saved["paired_prefix"]==7867 and focus_saved["attempted_ref"] is None and len(focus_saved["insertion_records"])==1,"Focus scope")
    b.v.require(d4["status"]=="VP05_D4_PREFLIGHT_NOT_RETENTION" and len(d4["result"]["new_shell_verified"])==159,"D4 scope")
    pins.update(d4["evidence"]);pins[str(FOCUS)]=FOCUS_SHA;pins[str(D4)]=D4_SHA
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
    snapshot_result={};screen_records=[];insertion_records=[];focus_record={};search_budget=[];completed=0;stop=None;checks=None;rounds=[];extra=[];seen=set(sources);probed=set();resume_checks=None;sweeps=[];pool=[];aux=[];frontier=collections.Counter();dependency=[];direct_complete=False;direct_stats={};focus={};memory=[];paired_prefix=0;attempted_ref=None;mandatory=[]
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
    rule_records=[];rule_attempt=None;global_checks=[];direct_records=[];direct_attempt=None;residual_checks=[];direct_checks=[]
    symmetry_records=[];symmetry_attempt=None;symmetry_audit=[];symmetry_residuals=[];symmetry_checks=[];symmetry_rank=[]
    direct_pivot_keys=[];nuisance_records=[];screened_rows=[];selected=[];combined_projection=[]
    try:
        import gc
        t=time.monotonic()
        b.r.check_pins({str(RECEIPT):RECEIPT_SHA,str(CACHE):CACHE_SHA})
        receipt=b.v.load(RECEIPT);rs=receipt["snapshot"]
        b.v.require(receipt["status"]=="VP05_STAGE5_SNAPSHOT_NOT_RETENTION" and receipt["stop"]=="snapshot_roundtrip_pass" and receipt["paired_prefix"]==7867 and receipt["attempted_ref"] is None and all(rs[k] for k in ("all_pivots_equal","diagnostic_match","focus_reduces_zero")) and rs["proof"] is False and rs["sha256"]==CACHE_SHA and CACHE.stat().st_size==rs["bytes"]==47155628,"Snapshot receipt")
        b.v.require(receipt["evidence"]==pins and receipt["sources"]==saved["sources"] and receipt["extra_sources"]==saved_resume["extra_sources"] and receipt["final_checks"]==resume_checks and receipt["unfinished_pool"]==focus_saved["unfinished_pool"],"Receipt source scope")
        count=joint.count_residuals(resume_checks,candidates)
        focus={k:v for k,v in count.items() if cov.sector(k)==203}
        b.v.require(len(count)==22 and set(count)==residual_keys and len(focus)==15,"Residual scope")
        pool=[(tuple(k),tuple(ij)) for k,ij in receipt["unfinished_pool"]]
        b.v.require(len(pool)==len(set(pool))==7867 and not set(pool)&(set(sources)|set(extra)) and pool[-1]==BEST,"Pool scope")
        def guard():
            check_host()
            if time.monotonic()>=deadline:raise TimeoutError("Joint search budget")
        pins.update({str(RECEIPT):RECEIPT_SHA,str(CACHE):CACHE_SHA,str(JOINT_REPORT):JOINT_SHA})
        b.r.check_pins({**pins,str(FRONTIER):FRONTIER_SHA,str(UPDATED):UPDATED_SHA})
        fr=b.v.load(FRONTIER);jr=b.v.load(JOINT_REPORT);uc=fr["updated_cache"]
        b.v.require(fr["status"]=="VP05_STAGE5_D4_FRONTIER_NOT_RETENTION" and fr["stop"]=="frontier_diagnostic_complete" and fr["paired_prefix"]==8071 and fr["attempted_ref"] is None and fr["auxiliary_stats_committed"] and fr["evidence"]==pins and uc["sha256"]==UPDATED_SHA and uc["bytes"]==UPDATED.stat().st_size==47642661 and uc["proof"] is False,"Updated receipt")
        b.v.require(jr["stop"]=="joint_candidates_exhausted" and fr["unfinished_pool"]==jr["unfinished_pool"] and fr["unfinished_auxiliary"]==jr["unfinished_auxiliary"] and fr["screen_records"]==jr["screen_records"] and fr["insertion_records"]==jr["insertion_records"] and fr["sources"]==saved["sources"] and fr["extra_sources"]==saved_resume["extra_sources"] and fr["final_checks"]==resume_checks,"Updated source scope")
        pool=[(tuple(k),tuple(ij)) for k,ij in fr["unfinished_pool"]]
        b.v.require(len(pool)==len(set(pool))==8071 and pool[:7867]==[(tuple(k),tuple(ij)) for k,ij in receipt["unfinished_pool"]] and not set(pool)&(set(sources)|set(extra)),"Updated pool")
        data=snap.load(UPDATED,UPDATED_SHA)
        expected={"pool":fr["unfinished_pool"],"candidates":[list(k) for k in sorted(candidates)],"residuals":fr["remaining"],"upper":[list(k) for k in sorted(focus)],"checks":resume_checks,"lanes":[{"main_stats":st,"aux_stats":at} for st,at in zip(fr["telemetry"],fr["unfinished_auxiliary"])]}
        engines,aux=snap.restore(data,expected,pins,deadline,guard)
        del data;gc.collect();guard()
        for e in engines:e.probe_limit=TOTAL_PROBE_CAP
        checks=evaluate_all()
        b.v.require(checks==resume_checks,"Updated diagnostic replay")
        row=substitute(p.q.exact_row(BEST[0],kernel[BEST[1]],*BEST[1]))
        normals=[e.probe(p.field_row(row,pt)) for e,pt in zip(engines,p.old.POINTS)]
        b.v.require([auxiliary_normal(n,a) for n,a in zip(normals,aux)]==[{},{}],"Focus row restore")
        fd=fr["frontier_diagnostic"]
        def encode_mod(row):
            return [[list(k),v] for k,v in sorted(row.items())]
        def target_pair(k):
            return [auxiliary_normal(e.probe(p.field_row(reduce(k),pt)),a) for e,a,pt in zip(engines,aux,p.old.POINTS)]
        b.v.require(len(fd["targets"])==24 and {tuple(x["target"]) for x in fd["targets"]}==set(count)|{tuple(k) for k in d4["targets"]},"Frontier diagnostic scope")
        for x in fd["targets"]:
            guard()
            b.v.require([encode_mod(n) for n in target_pair(tuple(x["target"]))]==x["normal"],"Updated frontier normal")
        paired_prefix=len(pool);completed=5460;direct_complete=True
        snapshot_result={"cache":str(UPDATED),"sha256":UPDATED_SHA,"restore_verify_s":round(time.monotonic()-t,3),"source_replay_executed":False,"prior_204_replay_executed":False,"diagnostic_match":True,"focus_reduces_zero":True,"frontier24_match":True}
        print("VP05_ADAPTIVE_CACHE_RESTORED",json.dumps(snapshot_result),flush=True)
        pins.update({str(FRONTIER):FRONTIER_SHA,str(UPDATED):UPDATED_SHA})
        mandatory=mandatory_inventory(boundary,candidates,rules,checks)
        dependency=dependency_inventory(checks,candidates)
        frontier.update({tuple(k):v for k,v in fr["frontier"]})
        direct_stats={"pool":len(pool),"auxiliary":[a.stats() for a in aux]}
        for e in engines:
            e.probe_limit=min(TOTAL_PROBE_CAP,e.probe_ops+NEW_PROBE_CAP)
            search_budget.append({"restored_ops":e.probe_ops,"limit":e.probe_limit})
        committed=set(sources)|set(extra)|set(pool)
        entries=fd["verified"]
        b.v.require(len(entries)==509 and fd["exact_checked"]==512 and len(fd["selected"])==32,"Adaptive inventory")
        selected={tuple(k) for k in fd["selected"]}
        refs=set()
        for item in entries:
            guard();k=tuple(item["seed"]);ij=tuple(item["operator"]);ref=(k,ij)
            b.v.require(ref not in refs and ref not in committed and ij in kernel and cov.sector(k) in (202,203) and p.q.scope(k,10,7,5) and sum(max(x-1,0) for x in k)<=2,"Joint ref scope")
            raw=p.q.exact_row(k,kernel[ij],*ij)
            b.v.require(p.encode(raw)==item["raw"],"Joint exact row")
            hits=set(raw)&selected&set.intersection(*(set(p.field_row(raw,pt)) for pt in p.old.POINTS))
            b.v.require({tuple(k) for k in item["common_hits"]}<=hits and bool(item["common_hits"]),"Adaptive common links")
            refs.add(ref)
        b.v.require(len(refs)==509,"Joint unique inventory")
        # All rows may participate, including rows with no direct residual link.
        for item in entries:
            guard();k=tuple(item["seed"]);ij=tuple(item["operator"])
            attempted_ref=[list(k),list(ij)]
            row=substitute(p.q.exact_row(k,kernel[ij],*ij))
            normals=[e.probe(p.field_row(row,pt)) for e,pt in zip(engines,p.old.POINTS)]
            before_stats=[a.stats() for a in aux]
            if any(normals):
                index=len(pool);pool.append((k,ij))
                for a,n in zip(aux,normals):a.insert(n,index)
                paired_prefix=len(pool)
                insertion_records.append({"seed":list(k),"operator":list(ij),"before":before_stats,"after":[a.stats() for a in aux]})
            attempted_ref=None
            screen_records.append({"seed":list(k),"operator":list(ij),"main_terms":[len(n) for n in normals],"auxiliary":[a.stats() for a in aux]})
            if len(screen_records)%32==0:
                print("VP05_ADAPTIVE_JOINT_PROGRESS",json.dumps({"processed":len(screen_records),"auxiliary":[a.stats() for a in aux]}),flush=True)
            if any(a.stats()["candidate_relations"] for a in aux):stop="candidate_relation_review";break
            if all(a.stats()["upper_rank"] for a in aux):stop="upper_witness_found";break
            if all(a.stats()["lower_rank"] for a in aux):stop="lower_witness_found";break
        if stop is None:stop="adaptive_candidates_exhausted"
        # Restore/replay baseline must match the pinned adaptive receipt before extension.
        from examples import three_loop_stage5_vp05_202203_lower_integration as li
        from examples import three_loop_stage5_vp05_202203_three_line_retry as tl
        integration_path=li.ROOT/"report_1796939116034703400.json"
        analytic_path=tl.ROOT/"report_1796939770211650700.json"
        adaptive_path=ROOT.parent/"vp05_stage5_202203_adaptive_joint"/"report_1796895952033096300.json"
        additions={str(integration_path):"3cd8a7d828703909d24f10c3d3c9febc99c7448a72d51bea720a919a26cee176",str(analytic_path):"63f9b5b676e2edf3d2323ccded6503877e41496c6e5fcade9730842eccd9b107",str(adaptive_path):"598804b4314b4ee3038dcb770c8f41fa21f201ca83cabf4339997007833619b1"}
        b.r.check_pins(additions)
        ar=b.v.load(adaptive_path);ir=b.v.load(integration_path);tr=b.v.load(analytic_path)
        b.v.require(stop=="adaptive_candidates_exhausted" and paired_prefix==8580 and attempted_ref is None and ar["unfinished_pool"]==[[list(k),list(ij)] for k,ij in pool] and ar["unfinished_auxiliary"]==[a.stats() for a in aux] and ar["final_checks"]==checks and ar["screen_records"]==screen_records,"Adaptive baseline replay")
        b.v.require(ir["status"]=="VP05_STAGE5_LOWER_INTEGRATION_NOT_RETENTION" and len(ir["audit"])==53 and all(x["exact_replay"] for x in ir["audit"]) and tr["status"]=="VP05_STAGE5_THREE_LINE_NOT_RETENTION" and not tr["unresolved"],"New rules scope")
        for source in (ar,ir,tr):
            for path,h in source["evidence"].items():
                b.v.require(path not in pins or pins[path]==h,"Evidence collision")
                pins[path]=h
        pins.update(additions);b.r.check_pins(pins)
        lower_rules={tuple(k):s.lower.decode(v) for k,v in ir["rules"]}
        analytic_rules={tuple(k):s.lower.decode(v) for k,v in tr["rules"]}
        b.v.require(len(lower_rules)==53 and len(analytic_rules)==51 and not set(lower_rules)&set(analytic_rules) and not (set(lower_rules)|set(analytic_rules))&(candidates|set(rules)|set(count)) and all(not set(v)&set(lower_rules) for v in lower_rules.values()),"Rule disjointness")
        for k,v in sorted(analytic_rules.items()):
            guard()
            b.v.require(reduce(k)==v and set(v)<=candidates,"Independent analytic replay")
        for x in ar["focus_record"].values():
            b.v.require([encode_mod(n) for n in target_pair(tuple(x["target"]))]==x["normal"],"Baseline focus replay")
        print("VP05_GLOBAL_RULE_BASELINE_PASS",json.dumps({"rank":[a.stats()["rank"] for a in aux],"analytic_replayed":51}),flush=True)
        for e in engines:e.probe_limit=min(TOTAL_PROBE_CAP,e.probe_ops+NEW_PROBE_CAP)
        # Keep main pivots unchanged. Add each valid identity to its quotient.
        # The existing auxiliary system is extended, not substituted in-place.
        rule_records=[];rule_attempt=None
        for k,v in sorted({**analytic_rules,**lower_rules}.items(),key=lambda x:(x[0] not in analytic_rules,x[0])):
            guard();rule_attempt=list(k)
            row={k:sp.S.One}
            for h,w in v.items():row[h]=row.get(h,0)-w
            # Do not use the analytic reduce() on the LHS: that would erase
            # the very column that was introduced by a raw lower rule.
            normals=[e.probe(p.field_row(row,pt)) for e,pt in zip(engines,p.old.POINTS)]
            before_stats=[a.stats() for a in aux]
            for a,n in zip(aux,normals):a.insert(n,8580+len(rule_records))
            rule_records.append({"target":list(k),"rule":p.encode(v),"kind":"analytic" if k in analytic_rules else "ibp","before":before_stats,"after":[a.stats() for a in aux]})
            rule_attempt=None
            if any(a.stats()["candidate_relations"] for a in aux):stop="candidate_relation_review";break
        else:stop="rule_integration_complete"
        print("VP05_GLOBAL_RULE_INSERTIONS",json.dumps({"processed":len(rule_records),"auxiliary":[a.stats() for a in aux]}),flush=True)
        global_checks=[]
        for x in targets:
            guard();pair=target_pair(x)
            global_checks.append({"target":list(x),"normal":[encode_mod(n) for n in pair],"candidate_only":[set(n)<=candidates for n in pair]})
        print("VP05_GLOBAL_RULE_DIAGNOSTICS",json.dumps({"ready":[sum(all(x["candidate_only"]) for x in global_checks[i:i+32]) for i in (0,32)]}),flush=True)
        # Reproduce the entire global receipt before adding original rows.
        global_path=ROOT.parent/"vp05_stage5_202203_global_rules"/"report_1796940100928840800.json"
        projection_path=ROOT.parent/"vp05_stage5_202203_residual_projection"/"report_1796940892683519400.json"
        more={str(global_path):"071bcf70cc89aa7402906cd8132746fc8a2f421d3c9239bcc59c34e180de5392",str(projection_path):"714029a928972f2fa38aaabb41b1d7f45cb63319507946276ae9d77f65fe4db9"}
        b.r.check_pins(more)
        gr=b.v.load(global_path);pr=b.v.load(projection_path)
        b.v.require(stop=="rule_integration_complete" and rule_records==gr["rule_records"] and global_checks==gr["global_checks"] and [a.stats() for a in aux]==gr["unfinished_auxiliary"],"Global baseline replay")
        b.v.require(pr["status"]=="VP05_STAGE5_RESIDUAL_PROJECTION_NOT_RETENTION" and pr["evidence"].get(str(global_path))==more[str(global_path)] and len(pr["verified"])==168,"Projection receipt")
        for path,h in pr["evidence"].items():
            b.v.require(path not in pins or pins[path]==h,"Evidence collision")
            pins[path]=h
        pins.update(more);b.r.check_pins(pins)
        print("VP05_DIRECT_JOINT_BASELINE_PASS",json.dumps({"rank":[a.stats()["rank"] for a in aux],"rules":104}),flush=True)
        committed=set(sources)|set(extra)|set(pool);refs=set()
        entries=sorted(pr["verified"],key=lambda x:(cov.sector(tuple(x["seed"]))!=202,-x["residual_hits"],tuple(x["seed"]),tuple(x["operator"])))
        for item in entries:
            guard();k=tuple(item["seed"]);ij=tuple(item["operator"]);ref=(k,ij)
            b.v.require(ref not in committed and ref not in refs and ij in kernel and cov.sector(k) in (202,203) and p.q.scope(k,10,7,5),"Direct source scope")
            raw=p.q.exact_row(k,kernel[ij],*ij)
            b.v.require(p.encode(raw)==item["raw"],"Direct original row")
            hits=set.intersection(*(set(p.field_row(raw,pt)) for pt in p.old.POINTS))&set(count)
            b.v.require(hits=={tuple(h) for h in item["hits"]} and len(hits)==item["residual_hits"] and bool(hits),"Direct hits")
            refs.add(ref)
        b.v.require(len(refs)==168 and collections.Counter(cov.sector(k) for k,ij in refs)=={202:37,203:131},"Direct inventory")
        # Distinct source indexes: original pool 0..8579, rules 8580..8683,
        # new original IBP rows 8684 onward. Retain even dependent rows.
        for item in entries:
            guard();k=tuple(item["seed"]);ij=tuple(item["operator"])
            direct_attempt=[list(k),list(ij)]
            raw=p.q.exact_row(k,kernel[ij],*ij)
            row=substitute(raw)
            normals=[e.probe(p.field_row(row,pt)) for e,pt in zip(engines,p.old.POINTS)]
            before_stats=[a.stats() for a in aux]
            index=8684+len(direct_records)
            before_keys=[set(a.piv) for a in aux]
            for a,n in zip(aux,normals):a.insert(n,index)
            added=[set(a.piv)-keys for a,keys in zip(aux,before_keys)]
            if cov.sector(k)==203:
                b.v.require(all(len(x)==1 for x in added),"Direct pivot gain")
                direct_pivot_keys.append([next(iter(x)) for x in added])
            direct_records.append({"seed":list(k),"operator":list(ij),"source_index":index,"before":before_stats,"after":[a.stats() for a in aux],"main_terms":[len(n) for n in normals]})
            direct_attempt=None
            if len(direct_records)%32==0 or len(direct_records)==37:
                print("VP05_DIRECT_JOINT_PROGRESS",json.dumps({"processed":len(direct_records),"auxiliary":[a.stats() for a in aux]}),flush=True)
            if any(a.stats()["candidate_relations"] for a in aux):stop="candidate_relation_review";break
        else:stop="direct_joint_complete"
        # Recompute images of the original residuals, not inherited main count.
        for k in sorted(count):
            guard();pair=target_pair(k)
            residual_checks.append({"target":list(k),"normal":[encode_mod(n) for n in pair],"candidate_only":[set(n)<=candidates for n in pair]})
        direct_checks=[]
        for k in targets:
            guard();pair=target_pair(k)
            direct_checks.append({"target":list(k),"normal":[encode_mod(n) for n in pair],"candidate_only":[set(n)<=candidates for n in pair]})
        print("VP05_DIRECT_JOINT_RESULT",json.dumps({"processed":len(direct_records),"auxiliary":[a.stats() for a in aux],"residual_candidate_only":sum(all(x["candidate_only"]) for x in residual_checks),"diagnostic_ready":[sum(all(x["candidate_only"]) for x in direct_checks[i:i+32]) for i in (0,32)]}),flush=True)
        # The direct receipt is immutable; compare all insertion and image records.
        direct_path=ROOT.parent/"vp05_stage5_202203_direct_joint"/"report_1796941277528388600.json"
        symmetry_path=ROOT.parent/"vp05_stage5_202203_residual_symmetry"/"report_1796943412229240000.json"
        newpins={str(direct_path):"f21b0b288729439289e8a6ba3b131a6ef5bdb595e792917b5041ab6d1da03874",str(symmetry_path):"342a2cebeeb9ff6cfff19a89e700dbe7bb5926e149faa7f2df54f91b835165d2"}
        b.r.check_pins(newpins);dr=b.v.load(direct_path);sr=b.v.load(symmetry_path)
        b.v.require(stop=="direct_joint_complete" and direct_records==dr["direct_records"] and residual_checks==dr["residual_checks"] and direct_checks==dr["direct_checks"] and [a.stats() for a in aux]==dr["unfinished_auxiliary"],"Direct baseline replay")
        b.v.require(sr["status"]=="VP05_STAGE5_RESIDUAL_SYMMETRY_NOT_RETENTION" and not sr["budget_stop"] and len(sr["records"])==22 and all(x["complete"] for x in sr["records"]),"Symmetry receipt")
        for path,h in sr["evidence"].items():
            b.v.require(path not in pins or pins[path]==h,"Evidence collision")
            pins[path]=h
        pins.update(newpins);b.r.check_pins(pins)
        symmetry_equations,symmetry_audit=symmetry_rows(sr,props,candidates,set(count),guard)
        print("VP05_SYMMETRY_JOINT_BASELINE_PASS",json.dumps({"rank":[a.stats()["rank"] for a in aux],"exact_replay":len(symmetry_audit)}),flush=True)
        for row in symmetry_equations:
            guard();symmetry_attempt=p.encode(row)
            before=[a.stats() for a in aux]
            normals=[e.probe(p.field_row(row,pt)) for e,pt in zip(engines,p.old.POINTS)]
            for a,n in zip(aux,normals):a.insert(n,8852+len(symmetry_records))
            symmetry_records.append({"row":p.encode(row),"before":before,"after":[a.stats() for a in aux]})
            symmetry_attempt=None
            b.v.require(not any(a.stats()["candidate_relations"] for a in aux),"Protected candidate relation")
        for k in sorted(count):
            guard();pair=target_pair(k)
            symmetry_residuals.append({"target":list(k),"normal":[encode_mod(n) for n in pair],"candidate_only":[set(n)<=candidates for n in pair]})
        for k in targets:
            guard();pair=target_pair(k)
            symmetry_checks.append({"target":list(k),"normal":[encode_mod(n) for n in pair],"candidate_only":[set(n)<=candidates for n in pair]})
        from examples.three_loop_stage5_vp05_202203_residual_projection import eliminate
        for lane,pt in enumerate(p.old.POINTS):
            rows=[{tuple(k):v for k,v in x["normal"][lane]} for x in symmetry_residuals]
            free=set().union(*(set(row) for row in rows))-candidates
            rank,_=eliminate(rows,free,pt[0],guard)
            symmetry_rank.append(rank)
        # Audit the actual inserted pivot keys (not just raw incidence).
        receipt=ROOT.parent/"vp05_stage5_202203_symmetry_joint"/"report_1796943832494898500.json"
        receipt_sha="f907087659c6f746654b2a56dc84c426b62b9fdd955a94832572b4f28629c266"
        b.r.check_pins({str(receipt):receipt_sha});srj=b.v.load(receipt)
        b.v.require(srj["stop"]=="symmetry_joint_complete" and symmetry_records==srj["symmetry_records"] and symmetry_audit==srj["symmetry_audit"] and symmetry_residuals==srj["symmetry_residuals"] and symmetry_checks==srj["symmetry_checks"] and symmetry_rank==[20,20] and [a.stats() for a in aux]==srj["unfinished_auxiliary"],"Symmetry baseline replay")
        pins[str(receipt)]=receipt_sha
        free_residual=[set().union(*(set(tuple(k) for k,v in x["normal"][lane]) for x in symmetry_residuals))-candidates for lane in range(2)]
        b.v.require(free_residual[0]==free_residual[1] and len(free_residual[0])==20,"Residual coordinates")
        survivors=free_residual[0]
        # The newly inserted 131 pivots are identified at insertion time.
        b.v.require(len(direct_pivot_keys)==131,"Direct pivot inventory")
        incidence=[collections.Counter(),collections.Counter()]
        for pair in direct_pivot_keys:
            guard()
            for lane,(k,a) in enumerate(zip(pair,aux)):
                original=a.piv[k]
                # Reduce only the tail: the leading pivot itself would cancel.
                tail={h:v for h,v in original.items() if h!=k}
                normal=auxiliary_normal(tail,a)
                unknown=set(normal)-candidates-survivors
                hits=set(normal)&survivors
                for h in unknown:
                    incidence[lane][h]+=1+len(hits)*4
                nuisance_records.append({"lane":lane,"pivot":list(k),"free_nuisance":[list(h) for h in sorted(unknown)],"residual_hits":[list(h) for h in sorted(hits)],"normal_terms":len(normal)})
        common=set(incidence[0])&set(incidence[1])
        ranked=sorted(common,key=lambda k:(-min(x[k] for x in incidence),sum(abs(v) for v in k),k))
        selected=ranked[:48]
        print("VP05_NUISANCE_BASELINE_PASS",json.dumps({"rank":[a.stats()["rank"] for a in aux],"residuals":len(survivors),"common_nuisance":len(common),"selected":len(selected)}),flush=True)
        committed=set(sources)|set(extra)|set(pool)|{(tuple(x["seed"]),tuple(x["operator"])) for x in direct_records}
        proposals=collections.Counter()
        for k in selected+sorted(survivors):
            guard()
            for seed,ijs in inverse.inverse_seeds(k,kernel).items():
                if cov.sector(seed) not in (202,203) or not p.q.scope(seed,10,7,5):continue
                for ij in ijs:
                    if (seed,ij) not in committed:
                        proposals[seed,ij]+=min(x[k] for x in incidence) if k in common else 8
        from examples import three_loop_stage5_vp05_202203_nuisance_projection as projection
        old_path=projection.SOURCE
        pr_path=projection.ROOT/"report_1796944893665995000.json"
        extra_pins={str(old_path):projection.SHA,str(pr_path):"6bb96eedb897381a73afc924427a1f2ee479e3bd7ff780c297c4f120c98e31c5"}
        b.r.check_pins(extra_pins);old=b.v.load(old_path);pr=b.v.load(pr_path)
        b.v.require(old["stop"]=="nuisance_screen_complete" and old["nuisance_records"]==nuisance_records and old["selected_nuisance"]==[list(k) for k in selected],"Nuisance receipt")
        refs=sorted(proposals,key=lambda r:(-proposals[r],sum(abs(v) for v in r[0]),r))
        encoded_refs=[[list(k),list(ij)] for k,ij in refs]
        b.v.require(len(refs)==624 and len(old["screened_rows"])==256 and encoded_refs[:256]==pr["source_refs"]==[[x["seed"],x["operator"]] for x in old["screened_rows"]],"Proposal order")
        b.v.require(pr["residual"]==[list(k) for k in sorted(survivors)] and pr["masters"]==[list(k) for k in sorted(candidates)] and all(x["full_rank"]==x["nuisance_rank"]==254 for x in pr["lanes"]),"Projection receipt")
        for path,h in pr["evidence"].items():
            b.v.require(path not in pins or pins[path]==h,"Evidence collision")
            pins[path]=h
        pins.update(extra_pins);b.r.check_pins(pins)
        screened_rows=list(old["screened_rows"])
        # Explicit resume file and digest; never silently accept a checkpoint.
        if args.resume:
            resume_path=ROOT/args.resume
            b.v.require(resume_path.parent==ROOT and resume_path.name==args.resume and bool(args.resume_sha),"Resume path")
            b.r.check_pins({str(resume_path):args.resume_sha})
            cp=b.v.load(resume_path)
            b.v.require(cp["status"]=="VP05_NUISANCE_REMAINING_CHECKPOINT" and cp["refs"]==encoded_refs and cp["baseline_sha"]==receipt_sha and cp["source_sha"]==projection.SHA and cp["rows"][:256]==screened_rows,"Checkpoint scope")
            b.v.require(256<=len(cp["rows"])<=624 and [[x["seed"],x["operator"]] for x in cp["rows"]]==encoded_refs[:len(cp["rows"])],"Checkpoint prefix")
            screened_rows=cp["rows"];pins[str(resume_path)]=args.resume_sha
        def checkpoint():
            b.r.check_pins(pins)
            path=ROOT/f"checkpoint_{time.time_ns()}.json"
            cov.save_report(path,{"status":"VP05_NUISANCE_REMAINING_CHECKPOINT","refs":encoded_refs,"rows":screened_rows,"baseline_sha":receipt_sha,"source_sha":projection.SHA,"evidence":pins})
            print("VP05_NUISANCE_REMAINING_CHECKPOINT",json.dumps({"path":str(path),"sha256":b.v.digest(path),"completed":len(screened_rows)}),flush=True)
        print("VP05_NUISANCE_REMAINING_START",json.dumps({"reused":len(screened_rows),"total":624}),flush=True)
        try:
            for seed,ij in refs[len(screened_rows):]:
                guard()
                raw=p.q.exact_row(seed,kernel[ij],*ij)
                row=substitute(raw)
                pair=[auxiliary_normal(e.probe(p.field_row(row,pt)),a) for e,pt,a in zip(engines,p.old.POINTS,aux)]
                nuisance=[set(n)-candidates-survivors for n in pair]
                hits=[set(n)&survivors for n in pair]
                score=[max(map(len,nuisance)),sum(map(len,nuisance)),-len(hits[0]&hits[1]),sum(map(len,pair))]
                screened_rows.append({"seed":list(seed),"operator":list(ij),"score":score,"normal":[encode_mod(n) for n in pair],"common_residual_hits":[list(k) for k in sorted(hits[0]&hits[1])]})
                if len(screened_rows)%64==0:checkpoint()
            stop="nuisance_remaining_complete"
        except (Cap,TimeoutError) as exc:
            stop="nuisance_remaining_partial:"+str(exc)
        checkpoint()
        # Projection uses saved quotient rows only; independent operation cap.
        for lane,pt in enumerate(p.old.POINTS):
            rows=[{tuple(k):v for k,v in x["normal"][lane]} for x in screened_rows]
            result=projection.project(rows,candidates,survivors,pt[0],guard)
            result["point"]=list(pt);combined_projection.append(result)
            print("VP05_NUISANCE_REMAINING_LANE",json.dumps({k:v for k,v in result.items() if k!="witnesses"}),flush=True)
        print("VP05_NUISANCE_REMAINING_RESULT",json.dumps({"screened":len(screened_rows),"total":624,"residual_relation_rank":[x["residual_relation_rank"] for x in combined_projection],"candidate_relation_rank":[x["candidate_relation_rank"] for x in combined_projection]}),flush=True)

    except Cap as exc:stop="modular_cap:"+str(exc)
    except TimeoutError:stop="time_budget"
    if attempted_ref is not None:
        # An interrupted two-point insertion is not a committed pair. Its
        # telemetry is diagnostic only; the immutable cache remains reusable.
        pool=pool[:paired_prefix]
    remaining=joint.count_residuals(checks,candidates) if checks is not None else None
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)] if checks is not None else None
    if stop is None and checks is not None and count and not any(e.candidate_relations for e in engines):stop="round_limit"
    # Preserve ordered sources and deterministic row ordering. No certificate
    # is claimed until a later trace-producing replay matches these rows.
    witnesses=[[replay_recipe(r,pt) for r in a.relations] for a,pt in zip(aux,p.old.POINTS)]
    memory.append({"phase":"final","pool":len(pool),**memory_sample()})
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_NUISANCE_REMAINING_NOT_RETENTION","combined_projection":combined_projection,"nuisance_records":nuisance_records,"screened_rows":screened_rows,"selected_nuisance":[list(k) for k in selected],"screen_matrix_mutated":False,"symmetry_records":symmetry_records,"symmetry_attempt":symmetry_attempt,"symmetry_audit":symmetry_audit,"symmetry_residuals":symmetry_residuals,"symmetry_checks":symmetry_checks,"symmetry_rank":symmetry_rank,"direct_records":direct_records,"direct_attempt":direct_attempt,"residual_checks":residual_checks,"direct_checks":direct_checks,"rule_records":rule_records,"rule_attempt":rule_attempt,"global_checks":global_checks,"baseline_sha256":BASELINE_SHA,"rounds":rounds,"sweeps":sweeps,"dependency_inventory":dependency,"direct_complete":direct_complete,"direct_stats":direct_stats,"frontier":[[list(k),v] for k,v in sorted(frontier.items())],"unfinished_pool":[[list(k),list(ij)] for k,ij in pool],"unfinished_auxiliary":[a.stats() for a in aux],"unfinished_witnesses":witnesses,"witness_encoding":"rank_only_replay_recipe_v1","pivot_order":"nuisance_then_upper_then_lower_lexmax","paired_prefix":paired_prefix,"attempted_ref":attempted_ref,"memory_samples":memory,"mandatory_s_inventory":mandatory,"aux_total_cap":AUX_TOTAL_CAP,"process_cap_bytes":PROCESS_CAP,"system_commit_reserve_bytes":COMMIT_RESERVE,"shell_mode":"cached_adaptive_joint","frontier_sha256":FRONTIER_SHA,"updated_cache_sha256":UPDATED_SHA,"snapshot":snapshot_result,"focus_sha256":FOCUS_SHA,"d4_sha256":D4_SHA,"focus_record":focus_record,"search_budget":search_budget,"screen_sha256":SCREEN_SHA,"screen_records":screen_records,"insertion_records":insertion_records,"dot_preflight_sha256":DOT_SHA,"provenance_verified":False,"extra_sources":[[list(k),list(ij)] for k,ij in extra],"checks_from_last_completed_round":True,"auxiliary_stats_committed":attempted_ref is None and rule_attempt is None and direct_attempt is None and symmetry_attempt is None and direct_complete,"source_replay_executed":False,"completed_rows":completed,"expected_rows":5460,"stop":stop,"telemetry":[e.telemetry() for e in engines],"ready":ready,"remaining":[[list(k),v] for k,v in sorted(remaining.items())] if remaining is not None else None,"final_checks":checks,"sources":saved["sources"],"dynamic_rules":[[list(k),p.encode(v)] for k,v in sorted(dynamic.items())],"integrated_rule_count":139,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_NUISANCE_REMAINING_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"rows":completed,"stop":stop,"ready":ready,"residuals":len(remaining) if remaining is not None else None,"telemetry":payload["telemetry"],"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def symmetry_rows(report,props,candidates,residuals,guard):
    # Independently check every saved map, not merely the certificate flags.
    identity=prior.s.identity
    mom=[identity.f.a.momentum(x) for x in props]
    loops=list(m.old.MOM[:3])
    polys=[identity.polynomial(v,x.mass) for v,x in zip(mom,props)]
    rows={};audit=[]
    b.v.require(len(report["relations"])==10,"Symmetry receipt count")
    for item in report["relations"]:
        guard()
        k=tuple(item["target"]);cert=item["certificate"]
        dst=tuple(cert["destination"] if item["kind"]=="affine" else item["base"])
        sl=identity.positive(k);dl=identity.positive(dst)
        perm=[i-1 for i in cert["destination_lines"]];signs=cert["signs"]
        b.v.require(k in residuals and cert["source_lines"]==[i+1 for i in sl] and sorted(perm)==sorted(dl) and len(signs)==len(sl)==len(perm) and all(v in (-1,1) for v in signs),"Map scope")
        mapping=sp.Matrix([sp.sympify(v,locals={str(x):x for x in m.old.MOM}) for v in cert.get("source_loop_in_destination",cert.get("mapping"))])
        T=mapping.jacobian(loops)
        det=T.det()
        b.v.require(abs(det)==1 and str(det)==cert["determinant"] and all(not v.has(*m.old.MOM) and v.is_Rational for v in T),"Jacobian")
        b.v.require(all(sp.expand(v-sum(v.coeff(x)*x for x in m.old.MOM))==0 for v in mapping),"Linear momentum")
        sub=dict(zip(loops,mapping))
        b.v.require(all((props[i].mass,k[i])==(props[h].mass,dst[h]) and sp.expand(mom[i].subs(sub,simultaneous=True)-sgn*mom[h])==0 for i,h,sgn in zip(sl,perm,signs)),"Denominator replay")
        num=sp.prod(identity.polynomial(sp.expand(mom[i].subs(sub,simultaneous=True)),props[i].mass)**(-v) for i,v in enumerate(k) if v<0)
        if item["kind"]=="affine":
            b.v.require(tuple(cert["source"])==k and sp.expand(num-sp.prod(polys[i]**(-v) for i,v in enumerate(dst) if v<0))==0,"Affine numerator")
            rhs={dst:sp.S.One}
        else:
            b.v.require(item["kind"]=="linear_numerator" and all(v>=0 for v in dst),"Linear scope")
            coeff=list(map(sp.sympify,cert["coefficients"]));constant=sp.sympify(cert["constant"])
            b.v.require(len(coeff)==12 and sp.expand(num-constant-sum(c*v for c,v in zip(coeff,polys)))==0,"Polynomial replay")
            rhs={dst:constant}
            for i,c in enumerate(coeff):
                if c:
                    h=list(dst);h[i]-=1;h=tuple(h);rhs[h]=rhs.get(h,0)+c
            rhs={h:sp.cancel(c) for h,c in rhs.items() if c}
            b.v.require(p.encode(rhs)==item["identity"],"Numerator identity receipt")
        b.v.require(p.encode(rhs)==item["rhs"] and set(rhs)<=candidates|residuals,"Direct RHS scope")
        row={k:sp.S.One}
        for h,c in rhs.items():row[h]=row.get(h,0)-c
        row={h:sp.cancel(c) for h,c in row.items() if c}
        b.v.require(bool(set(row)&residuals),"Nontrivial residual identity")
        lead=max(set(row)&residuals);scale=row[lead]
        row={h:sp.cancel(c/scale) for h,c in row.items()}
        rows[tuple((h,str(c)) for h,c in sorted(row.items()))]=row
        audit.append({"target":list(k),"kind":item["kind"],"determinant":str(det),"exact_replay":True})
    unique=list(rows.values())
    cols=sorted(residuals)
    b.v.require(len(unique)==2 and sp.Matrix([[row.get(k,0) for k in cols] for row in unique]).rank()==2,"Independent residual identities")
    return unique,audit

def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        ap=argparse.ArgumentParser();ap.add_argument("--seconds",type=int,default=3600);ap.add_argument("--rounds",type=int,default=20);ap.add_argument("--probes",type=int,default=256);ap.add_argument("--frontier",type=int,default=64);ap.add_argument("--resume");ap.add_argument("--resume-sha");args=ap.parse_args()
        b.v.require(300<=args.seconds<=3600 and 1<=args.rounds<=20 and 1<=args.probes<=256 and 1<=args.frontier<=128,"Arguments")
        run(args)
if __name__=="__main__":main()
