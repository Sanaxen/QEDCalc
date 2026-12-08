"""Bounded sector204 s6 boundary pilot using direct analytic lower-sector substitution.
Not full closure: no independence inference from candidate-protected modular traces.
"""
import argparse, functools, json, shutil, time
from pathlib import Path
from examples import three_loop_stage5_vp05_s_stop_inventory as stop
from examples import three_loop_vp05_parent_exact_audit as audit
from examples import three_loop_vp05_parent_exact as exact
from examples import three_loop_vp05_boundary202203 as boundary
from examples import three_loop_vp05_parent_common as common
from examples.vp05_contraction_dp import Contractions

f,p,a,old,sp,gap,q=audit.f,audit.p,audit.a,audit.old,audit.sp,audit.gap,audit.q
c,r,v=stop.c,stop.r,stop.v
REPORT="three_loop_stage5_vp05_s_stop_inventory_1796680477094799300.json"
SHA="70033d32eee6d7391a45e76197461c1665dc01036aceb1fcb86db82a6772ce45"
ROOT=c.ROOT/"output"/"vp05_stage5_parent204_shell02"
SECTOR=204
BASE=tuple(int(bool(SECTOR&(1<<i))) for i in range(12))
# Full exact-sector envelope; pilot targets are the pure sixth powers, not representatives.
def pilot_targets():
    return [tuple(x-6 if i==j else x for i,x in enumerate(BASE)) for j,x in enumerate(BASE) if not x]
def schedule(targets):
    seeds={BASE}
    for ex in targets:
        seeds.add(ex)
        for j,x in enumerate(ex):
            if x<0:
                k=list(ex);k[j]+=1;seeds.add(tuple(k))
                for i,y in enumerate(ex):
                    if y==0:
                        k=list(ex);k[j]+=1;k[i]-=1;seeds.add(tuple(k))
            elif x>0:
                k=list(ex);k[j]+=1;seeds.add(tuple(k))
    return sorted(seeds,key=lambda k:(sum(-x for x in k if x<0),sum(max(x-1,0) for x in k),k))
class Extended(f.Reducer):
    # Same polynomial and tensor formula as the existing reducer; extended degree
    # is provisional until independently checked. Never mutate global caps.
    def __init__(self,*args):
        super().__init__(*args)
        self.dp=Contractions(self.guard)
    def _moment(self,mon,powers):
        self.guard()
        ranks=[0,0,0]
        for (i,j),power in zip(f.PAIRS,mon):
            if i<3:ranks[i]+=power
            if j<3:ranks[j]+=power
        if any(k%2 for k in ranks):return sp.S.Zero
        ranks=[k//2 for k in ranks]
        factor=sp.prod(f.radial(p,k)/sp.prod(f.D+2*j for j in range(k)) for p,k in zip(powers,ranks))
        if not factor:return sp.S.Zero
        before=self.dp.states
        terms=self.dp.polynomial(f.PAIRS,mon)
        self.count+=self.dp.states-before
        self.guard()
        pp,pq,qq=(old.dot(3,3),old.dot(3,4),old.dot(4,4))
        return sp.cancel(factor*sum(coef*f.D**d*pp**i*pq**j*qq**k for (d,i,j,k),coef in terms))
    def reduce(self,ex):
        self.guard()
        s,d=a.degrees(ex)
        if gap.sector(ex)!=self.sec or len(ex)!=12 or s>7 or d>4:raise RuntimeError("Outside extended envelope")
        poly=sp.Poly(1,*f.X)
        for i,x in enumerate(ex):
            if x<0:
                poly*=self.polys[i]**(-x)
                if len(poly.terms())>f.MAX_POLY_TERMS:raise RuntimeError("Polynomial support cap")
        powers=tuple(ex[i] for i in self.lines)
        return sp.cancel(sum(coef*self.moment(mon,powers) for mon,coef in poly.terms()))
def sub(row,reducers,reduce,candidates):
    out={};used={};blocked={}
    for ex,coef in row.items():
        sec=gap.sector(ex);key=ex
        if ex not in candidates:
            if sec in reducers:
                s,d=a.degrees(ex)
                if s<=7 and d<=4:
                    val=reduce(ex);used[ex]=val;key=f.a.CAND;coef*=val
                else:blocked[ex]=(s,d)
            elif any(sec!=k and sec&k==sec for k in reducers):
                used[ex]=sp.S.Zero;continue
        out[key]=out.get(key,0)+coef
    out={k:sp.cancel(x) for k,x in out.items()}
    return {k:x for k,x in out.items() if x},used,blocked
def run(hours):
    started=time.monotonic();deadline=started+hours*3600
    def progress(tag,**data):
        print(tag,json.dumps({"elapsed_s":round(time.monotonic()-started,2),"free_bytes":shutil.disk_usage(c.ROOT/"output").free,**data}),flush=True)
    progress("VP05_SHELL_PREFLIGHT_BEGIN")
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Pilot budget")
        if shutil.disk_usage(c.ROOT/"output").free<r.FLOOR:raise RuntimeError("Disk reserve")
        f.e.b.a.memory()
    report=c.AUDIT_DIR/REPORT
    v.require(v.digest(report)==SHA,"Inventory SHA")
    data=v.load(report)
    v.require(data["status"]=="VP05_S_STOP_INVENTORY_NOT_CLOSURE" and data["last_sector"]==204,"Inventory identity")
    pins=dict(data["evidence"]);pins[str(report)]=SHA;r.check_pins(pins)
    pre=v.load(c.AUDIT_DIR/stop.s.l.REPORT)
    v.require(v.digest(c.AUDIT_DIR/stop.s.l.REPORT)==stop.s.l.SHA and v.digest(c.DEFERRED_PATH)==pre["ledger_sha256"],"Preflight/ledger")
    candidates={gap.indices(x) for x in pre["candidate_masters"]}
    v.require(len(candidates)==63 and None not in candidates and BASE in candidates and f.a.CAND in candidates,"Candidate scope")
    prior=audit.ROOT/"audit.json"
    v.require(pins.get(str(prior))==common.SHA and v.digest(prior)==common.SHA,"Prior exact audit")
    prior_data=v.load(prior)
    v.require(len(prior_data["results"])==16 and all(x["exact_identity_verified"] for x in prior_data["results"]),"Prior proof scope")
    targets=pilot_targets();seeds=schedule(targets)
    v.require(not set(targets)&candidates and all(gap.sector(k)==204 for k in seeds),"Pilot target scope")
    envelope_count=sum(1 for _ in boundary.envelope(204,8,6,2))
    v.require(envelope_count==45045,"Envelope count")
    spec=old.build_family_spec("VP05_full");kernel=old.build_kernel(spec.propagators)
    v.require(old.digest(kernel)==f.e.b.c.PIN and len(kernel)==15,"Kernel")
    pilot=v.load(a.PILOT)
    v.require(v.digest(a.PILOT)==a.SHA,"Pilot SHA")
    # The three lower sectors are independently centered massive tadpoles.
    reducers={sec:Extended(spec.propagators,sec,deadline) for sec in f.SECTORS}
    v.require(all(x.map in pilot["maps"] for x in reducers.values()),"Affine maps")
    @functools.lru_cache(maxsize=2048)
    def reduce(ex):
        guard();red=reducers[gap.sector(ex)];a.begin_seed(red);return red.reduce(ex)
    # New degree-seven capability: exact IBP checks at degree-six pure
    # numerator seeds for each lower sector. No extrapolated proof from samples.
    progress("VP05_SHELL_PREFLIGHT_PASS",pins=len(pins),targets=len(targets),seeds=len(seeds))
    ROOT.mkdir(exist_ok=True)
    checks=[]
    check_scope={"version":2,"inventory_sha256":SHA,"kernel":f.e.b.c.PIN,"pilot_sha256":a.SHA,"engine":"multiplicity_dp_v1"}
    for sec,red in reducers.items():
        base=f.scalar(sec)
        for j,x in enumerate(base):
            if x:continue
            ex=tuple(y-6 if i==j else y for i,y in enumerate(base))
            for ij,entries in sorted(kernel.items()):
                guard()
                dest=ROOT/f"check_{len(checks):04d}.json"
                raw=q.exact_row(ex,entries,*ij)
                meta={"scope":check_scope,"sector":sec,"seed":list(ex),"operator":list(ij),"raw":p.encode(raw)}
                if dest.exists():
                    saved=v.load(dest);body=saved["body"]
                    v.require(a.checksum(body)==saved["sha256"] and body["meta"]==meta,"Saved precheck integrity/scope")
                    values={tuple(k):sp.sympify(x,locals={"z":f.Z,"d":f.D}) for k,x in body["coefficients"]}
                    expected={k for k in raw if gap.sector(k)==sec}
                    v.require(set(values)==expected and all(a.degrees(k)[0]<=7 and a.degrees(k)[1]<=4 for k in expected),"Saved coefficient scope")
                    v.require(all(gap.sector(k)==sec or gap.sector(k)&sec==gap.sector(k) for k in raw),"Saved subset scope")
                    v.require(sp.cancel(sum(raw[k]*values[k] for k in expected))==0,"Saved precheck replay")
                    checks.append({"sector":sec,"seed":list(ex),"operator":list(ij),"unknown":[],"residual":"0"})
                    pins[str(dest)]=v.digest(dest)
                    progress("VP05_SHELL_ANALYTIC_CHECK",done=len(checks),total=405,sector=sec,reused=True)
                    continue
                progress("VP05_SHELL_ANALYTIC_BEGIN",done=len(checks),total=405,sector=sec,seed=list(ex),operator=list(ij))
                values={}
                residual=sp.S.Zero;unknown=[]
                for k,coef in raw.items():
                    sk=gap.sector(k)
                    if sk==sec and a.degrees(k)[0]<=7 and a.degrees(k)[1]<=4:
                        values[k]=reduce(k);residual+=coef*values[k]
                    elif sk!=sec and sk&sec==sk:pass
                    else:unknown.append(list(k))
                value=sp.cancel(residual)
                v.require(not unknown and value==0,"Extended analytic IBP failure or unsupported term")
                body={"meta":meta,"coefficients":p.encode(values)}
                old.atomic(dest,{"body":body,"sha256":a.checksum(body)})
                pins[str(dest)]=v.digest(dest)
                checks.append({"sector":sec,"seed":list(ex),"operator":list(ij),"unknown":unknown,"residual":str(value)})
                progress("VP05_SHELL_ANALYTIC_CHECK",done=len(checks),total=405,sector=sec,reused=False,dp_states=red.dp.states)
    ROOT.mkdir(exist_ok=True)
    scope={"version":2,"parent_sha256":SHA,"kernel":f.e.b.c.PIN,"targets":[list(k) for k in targets],"seeds":[list(k) for k in seeds],"envelope_count":envelope_count}
    meta=ROOT/"scope.json"
    if meta.exists():v.require(v.load(meta)==scope,"Saved scope mismatch")
    else:
        with meta.open("x",encoding="utf-8") as out:json.dump(scope,out)
    rows=[];counts={"raw_terms":0,"after_terms":0,"blocked_rows":0,"degree7_used":0};completed=0
    for i,ex in enumerate(seeds):
        guard();dest=ROOT/f"seed{i:04d}.json"
        records=[]
        if dest.exists():
            saved=v.load(dest)
            v.require(saved["scope"]==scope and saved["seed"]==list(ex) and len(saved["rows"])==15,"Saved seed scope")
            # Recompute only original rows, and check stored substitutions against
            # the current analytic formula, not just stored success flags.
        for ij,entries in sorted(kernel.items()):
            guard();raw=q.exact_row(ex,entries,*ij)
            reduced,used,blocked=sub(raw,reducers,reduce,candidates)
            records.append({"operator":list(ij),"raw":p.encode(raw),"substituted":p.encode(reduced),"analytic":p.encode(used),"blocked":[list(k) for k in sorted(blocked)]})
            counts["raw_terms"]+=len(raw);counts["after_terms"]+=len(reduced)
            counts["blocked_rows"]+=bool(blocked);counts["degree7_used"]+=sum(a.degrees(k)[0]==7 for k in used)
            rows.append(reduced)
        payload={"scope":scope,"seed":list(ex),"rows":records}
        if dest.exists():v.require(saved==payload,"Seed replay mismatch")
        else:old.atomic(dest,payload)
        pins[str(dest)]=v.digest(dest);completed+=1
        print("VP05_PARENT204_SHELL_SEED",completed,len(seeds),json.dumps(counts),flush=True)
    trials=[]
    for pt in old.POINTS:
        guard();eng=exact.Trace(pt[0],candidates,deadline)
        progress("VP05_SHELL_MODULAR_BEGIN",point=list(pt),rows=len(rows))
        for i,row in enumerate(rows):
            guard();eng.insert_source(p.field_row(row,pt),i)
            if (i+1)%25==0 or i+1==len(rows):progress("VP05_SHELL_MODULAR",point=list(pt),done=i+1,total=len(rows),rank=len(eng.piv))
        result=[eng.target(k) for k in targets]
        trials.append({"point":list(pt),"rank":len(eng.piv),"candidate_relations":eng.candidate_relations,"targets":result,"operations":eng.ops,"terms":eng.terms})
    r.check_pins(pins)
    payload={"status":"VP05_PARENT204_SHELL_PILOT_NOT_CLOSURE","scope":scope,"analytic_ibp_checks":checks,"counts":counts,"completed_seeds":completed,"trials":trials,"prior_exact_targets":16,"full_closure_proven":False,"evidence":pins}
    dest=ROOT/f"report_{time.time_ns()}.json"
    with dest.open("x",encoding="utf-8") as out:json.dump(payload,out,indent=2)
    print("VP05_PARENT204_SHELL_PILOT_NOT_CLOSURE",json.dumps({"counts":counts,"seeds":completed,"targets":len(targets),"envelope":envelope_count,"candidate_only":[sum(t["candidate_only"] for t in x["targets"]) for x in trials],"analytic_pass":sum(not x["unknown"] for x in checks)}),flush=True)
    print("VP05_PARENT204_SHELL_REPORT",dest,flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=2:ap.error("Budget <=2 hours")
    with c._controller_lock():
        c._cache_registry_once()
        v.require(set(c.execution_families())==set(c._load_deferred()["active"])=={stop.F},"Registry scope")
        run(args.hours)
if __name__=="__main__":main()
