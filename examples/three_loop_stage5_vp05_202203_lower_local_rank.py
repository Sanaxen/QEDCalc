"""Independent local modular reduction; no proper-subsector columns dropped."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_lower_frontier as f
j=f.j
ROOT=f.ROOT.parent/"vp05_stage5_202203_lower_local_rank"
SOURCE=f.ROOT/"report_1796937547444722000.json"
SHA="74f5f36b20b7cfbe2337a14328bf92befa8fda782ca3939f6e9d536a60fa4804"
def order(k,sec,targets,masters):
    return (0 if k in masters else 1 if f.sector(k)!=sec else 2 if k in targets else 3,f.degree(k),k)
class Local:
    def __init__(self,prime,sec,targets,masters,guard):
        self.p=prime;self.sec=sec;self.targets=set(targets);self.masters=set(masters);self.guard=guard
        self.piv={};self.terms=0;self.ops=0;self.columns=set()
    def key(self,k):return order(k,self.sec,self.targets,self.masters)
    def normal(self,row):
        row=dict(row);free={}
        while row:
            self.guard()
            if len(row)+len(free)>20000 or self.ops>6000000:raise j.Cap("local fill/ops")
            k=max(row,key=self.key)
            if k not in self.piv:
                free[k]=row.pop(k);continue
            c=row[k];pr=self.piv[k]
            for h,v in pr.items():
                z=(row.get(h,0)-c*v)%self.p
                if z:row[h]=z
                else:row.pop(h,None)
            self.ops+=len(pr)
        return free
    def insert(self,row):
        self.columns.update(row)
        n=self.normal(row)
        if not n:return
        k=max(n,key=self.key);scale=pow(n[k],-1,self.p)
        n={h:v*scale%self.p for h,v in n.items()}
        if self.terms+len(n)>500000:raise j.Cap("local terms")
        self.piv[k]=n;self.terms+=len(n)
    def stats(self):
        return {"rank":len(self.piv),"columns":len(self.columns),"terms":self.terms,"ops":self.ops,"nuisance_projection_rank":sum(self.key(k)[0]==3 for k in self.piv),"target_projection_increment":sum(self.key(k)[0]==2 for k in self.piv),"lower_projection_increment":sum(self.key(k)[0]==1 for k in self.piv),"master_relation_rank":sum(self.key(k)[0]==0 for k in self.piv)}
def classify(row,sec,masters):
    unknown=set(row)-masters
    if not unknown:return "candidate_only"
    if all(f.sector(k)!=sec and f.sector(k)&sec==f.sector(k) for k in unknown):return "conditional_lower"
    return "unresolved"
def run():
    start=time.monotonic()
    def guard():
        if time.monotonic()-start>=240:raise TimeoutError("local budget")
        j.check_host()
    guard()
    pins={str(SOURCE):SHA};j.b.r.check_pins(pins)
    src=j.b.v.load(SOURCE)
    j.b.v.require(src["status"]=="VP05_STAGE5_LOWER_FRONTIER_NOT_RETENTION" and not src["matrix_mutated"],"Source scope")
    pins.update(src["evidence"]);pins[str(SOURCE)]=SHA;j.b.r.check_pins(pins)
    boundary=j.b.v.load(j.s.lower.SOURCE);report=j.b.v.load(j.SOURCE)
    j.b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA and pins.get(str(j.SOURCE))==j.SHA,"Rule pins")
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    rules={tuple(k):j.s.lower.decode(v) for k,v in report["integrated_rules"]}
    j.b.v.require(len(masters)==63 and len(rules)==139 and all(set(v)<=masters for v in rules.values()),"Rules")
    props=j.m.old.build_family_spec("VP05_full").propagators
    kernel=j.m.old.build_kernel(props)
    j.b.v.require(j.m.old.digest(kernel)==j.b.f.e.b.c.PIN,"Kernel")
    # Only pinned integrated rules are applied; no unproved zero assumptions.
    def substitute(raw):
        out={}
        for k,c in raw.items():
            for h,v in rules.get(k,{k:j.sp.S.One}).items():out[h]=out.get(h,0)+c*v
        return {k:v for k,x in out.items() if (v:=j.sp.cancel(x))!=0}
    results=[]
    for sec,nrows,ntargets,npure in ((75,132,1,30),(139,512,55,215)):
        lane=next(x for x in src["lanes"] if x["sector"]==sec)
        targets={tuple(x["key"]) for x in lane["targets"]}
        entries=lane["local_ibp"]["verified"]
        j.b.v.require(len(targets)==ntargets and len(entries)==nrows and not targets&masters and all(f.sector(k)==sec for k in targets),"Local scope")
        refs=set();rows=[]
        for x in sorted(entries,key=lambda x:(x["outside_sector_terms"]!=0,x["seed"],x["operator"])):
            guard();k=tuple(x["seed"]);ij=tuple(x["operator"])
            j.b.v.require((k,ij) not in refs and f.sector(k)==sec and ij in kernel and j.p.q.scope(k,9,7,4),"IBP ref")
            refs.add((k,ij));raw=j.p.q.exact_row(k,kernel[ij],*ij)
            j.b.v.require(j.p.encode(raw)==x["raw"] and all(f.sector(h)&sec==f.sector(h) for h in raw) and sum(f.sector(h)!=sec for h in raw)==x["outside_sector_terms"],"Exact row")
            rows.append((k,ij,substitute(raw),x["outside_sector_terms"]==0))
        j.b.v.require(sum(x[3] for x in rows)==npure,"Pure scope")
        engines=[Local(pt[0],sec,targets,masters,guard) for pt in j.p.old.POINTS]
        stages=[]
        def evaluate(label):
            checks=[]
            for k in sorted(targets):
                pair=[e.normal(j.p.field_row(substitute({k:j.sp.S.One}),pt)) for e,pt in zip(engines,j.p.old.POINTS)]
                kinds=[classify(row,sec,masters) for row in pair]
                checks.append({"target":list(k),"classification":kinds,"normal":[[[list(h),v] for h,v in sorted(row.items())] for row in pair],"same_support":set(pair[0])==set(pair[1])})
            stats=[e.stats() for e in engines]
            item={"stage":label,"stats":stats,"checks":checks,"both_candidate_only":sum(x["classification"]==["candidate_only"]*2 for x in checks),"both_conditional_lower":sum(x["classification"]==["conditional_lower"]*2 for x in checks),"master_relation_detected":any(x["master_relation_rank"] for x in stats)}
            stages.append(item)
            print("VP05_LOWER_LOCAL_STAGE",json.dumps({"sector":sec,**{k:v for k,v in item.items() if k!="checks"}}),flush=True)
        for i,(k,ij,row,pure) in enumerate(rows,1):
            guard()
            for e,pt in zip(engines,j.p.old.POINTS):e.insert(j.p.field_row(row,pt))
            if i==npure:evaluate("pure")
        evaluate("all")
        results.append({"sector":sec,"sources":[[list(k),list(ij)] for k,ij,row,pure in rows],"stages":stages})
    j.b.r.check_pins(pins)
    ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_LOWER_LOCAL_RANK_NOT_RETENTION","results":results,"evidence":pins,"full_closure_proven":False,"promotion_ready":False,"exact_proof":False})
    print("VP05_LOWER_LOCAL_RANK_REPORT",str(path),flush=True)
    print("VP05_STAGE5_LOWER_LOCAL_RANK_NOT_RETENTION",json.dumps({"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with j.b.c._controller_lock():
        j.b.c._cache_registry_once()
        j.b.v.require(set(j.b.c.execution_families())==set(j.b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
