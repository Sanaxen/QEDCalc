"""Read-only quotient diagnostic: rank of residual coordinates modulo nuisance and masters."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_global_rules as g
b=g.b;p=g.p;cov=g.cov
ROOT=g.ROOT.parent/"vp05_stage5_202203_residual_projection"
SOURCE=g.ROOT/"report_1796940100928840800.json"
SHA="071bcf70cc89aa7402906cd8132746fc8a2f421d3c9239bcc59c34e180de5392"
def eliminate(rows,keep,prime,guard=lambda:None):
    piv={};relations=[]
    for idx,raw in enumerate(rows):
        guard();row=dict(raw);trace={idx:1}
        while True:
            guard()
            keys=set(row)&keep
            if not keys:
                relations.append((row,trace));break
            k=max(keys)
            if k not in piv:
                scale=pow(row[k],-1,prime)
                piv[k]=({h:v*scale%prime for h,v in row.items()},{h:v*scale%prime for h,v in trace.items()})
                break
            pr,pt=piv[k];c=row[k]
            for dest,src in ((row,pr),(trace,pt)):
                for h,v in src.items():
                    z=(dest.get(h,0)-c*v)%prime
                    if z:dest[h]=z
                    else:dest.pop(h,None)
    return len(piv),relations
def enc(row):return [[list(k),v] for k,v in sorted(row.items())]
def run():
    start=time.monotonic()
    def guard():
        g.check_host()
        if time.monotonic()-start>=240:raise TimeoutError("Projection budget")
    b.r.check_pins({str(SOURCE):SHA});src=b.v.load(SOURCE)
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_GLOBAL_RULES_NOT_RETENTION" and src["stop"]=="rule_integration_complete" and src["rule_attempt"] is None and src["auxiliary_stats_committed"] and len(src["rule_records"])==104 and all(x["rank"]==8653 for x in src["unfinished_auxiliary"]),"Global receipt")
    boundary=b.v.load(g.s.lower.SOURCE)
    b.v.require(pins.get(str(g.s.lower.SOURCE))==g.s.lower.SHA,"Boundary pin")
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residual={tuple(k) for k,v in src["remaining"]}
    checks=src["global_checks"]
    b.v.require(len(masters)==63 and len(residual)==22 and len(checks)==64,"Scope")
    targets=[tuple(x["target"]) for x in checks]
    b.v.require(len(set(targets))==64,"Target uniqueness")
    result=[];incidences=[]
    for lane,pt in enumerate(p.old.POINTS):
        prime=pt[0];rows=[{tuple(k):v for k,v in x["normal"][lane]} for x in checks]
        keys=set().union(*(set(r) for r in rows));nuisance=keys-residual-masters
        rn,rel=eliminate(rows,nuisance,prime,guard)
        rnt,_=eliminate(rows,nuisance|residual,prime,guard)
        full,_=eliminate(rows,keys,prime,guard)
        # These are combinations of target images, NOT homogeneous IBP equations.
        combos=[{"normal":enc(row),"target_coefficients":[[list(targets[h]),v] for h,v in sorted(trace.items())]} for row,trace in rel]
        incidence=collections.Counter(k for row in rows if set(row)&residual for k in set(row)&nuisance)
        incidences.append(incidence)
        item={"point":list(pt),"nuisance_rank":rn,"nuisance_residual_rank":rnt,"image_rank":full,"residual_image_increment":rnt-rn,"target_combinations":combos,"nuisance_columns":len(nuisance),"residual_columns":len(keys&residual),"master_columns":len(keys&masters),"direct_residual_images":[{"target":list(t),"residual_hits":len(set(row)&residual),"nuisance_hits":len(set(row)&nuisance)} for t,row in zip(targets,rows)],"incidence":[[list(k),v] for k,v in sorted(incidence.items())]}
        result.append(item)
        print("VP05_RESIDUAL_PROJECTION_LANE",json.dumps({k:v for k,v in item.items() if k not in ("target_combinations","direct_residual_images","incidence")}),flush=True)
    common=set(incidences[0])&set(incidences[1])
    ranked=sorted(common,key=lambda k:(-min(x[k] for x in incidences),sum(abs(v) for v in k),k))
    props=g.m.old.build_family_spec("VP05_full").propagators;kernel=g.m.old.build_kernel(props)
    b.v.require(g.m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    seen={(tuple(x["seed"]),tuple(x["operator"])) for x in src["sources"]}
    seen.update((tuple(k),tuple(ij)) for name in ("extra_sources","unfinished_pool") for k,ij in src[name])
    scores=collections.Counter()
    for k in ranked[:32]+sorted(residual):
        guard()
        for seed,ijs in g.inverse.inverse_seeds(k,kernel).items():
            if cov.sector(seed) not in (202,203) or not p.q.scope(seed,10,7,5):continue
            for ij in ijs:
                if (seed,ij) not in seen:scores[seed,ij]+=100 if k in residual else min(x[k] for x in incidences)
    verified=[]
    for seed,ij in sorted(scores,key=lambda r:(-scores[r],sum(abs(v) for v in r[0]),r))[:512]:
        guard();raw=p.q.exact_row(seed,kernel[ij],*ij)
        hits=set.intersection(*(set(p.field_row(raw,pt)) for pt in p.old.POINTS))&(set(ranked[:32])|residual)
        if hits:verified.append({"seed":list(seed),"operator":list(ij),"raw":p.encode(raw),"hits":[list(k) for k in sorted(hits)],"residual_hits":len(hits&residual)})
    b.r.check_pins(pins);guard();ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    g.cov.save_report(path,{"status":"VP05_STAGE5_RESIDUAL_PROJECTION_NOT_RETENTION","lanes":result,"common_incidence":len(common),"selected":[list(k) for k in ranked[:32]],"inverse_refs":len(scores),"verified":verified,"matrix_mutated":False,"homogeneous_witness_proven":False,"symmetry_checked":False,"evidence":pins})
    print("VP05_RESIDUAL_PROJECTION_REPORT",str(path),flush=True)
    print("VP05_STAGE5_RESIDUAL_PROJECTION_NOT_RETENTION",json.dumps({"verified":len(verified),"inverse_refs":len(scores),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
