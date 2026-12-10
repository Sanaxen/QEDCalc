"""Project saved homogeneous IBP quotient rows, preserving sampled witnesses."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_nuisance_frontier as j
b=j.b;p=j.p
ROOT=j.ROOT.parent/"vp05_stage5_202203_nuisance_projection"
SOURCE=j.ROOT/"report_1796944352545311600.json"
SHA="d8637a7734978adb1703a5be746b93d58699edf231fc2ca6e1bb4a48cded6077"

def encode(row):
    return [[list(k),v] for k,v in sorted(row.items())]

def project(rows,masters,residual,prime,guard=lambda:None):
    # Eliminate nuisance first, then residual, then protected coordinates.
    # The rows are homogeneous equations modulo the saved baseline.
    piv={};witnesses=[];terms=0;ops=0
    keys=set().union(*(set(r) for r in rows))
    nuisance=keys-masters-residual
    for i,raw in enumerate(rows):
        row=dict(raw);trace={i:1}
        while row:
            guard()
            if terms+len(row)+len(trace)>1000000 or ops>90000000:
                raise RuntimeError("Projection resource cap")
            active=set(row)
            lead=max((active&nuisance) or (active&residual) or active)
            if lead not in piv:
                scale=pow(row[lead],-1,prime)
                row={k:v*scale%prime for k,v in row.items()}
                trace={k:v*scale%prime for k,v in trace.items()}
                piv[lead]=(row,trace);terms+=len(row)+len(trace)
                if lead not in nuisance:
                    # Verify the stored combination against all input rows.
                    replay={}
                    for idx,c in trace.items():
                        guard()
                        for k,v in rows[idx].items():
                            z=(replay.get(k,0)+c*v)%prime
                            if z:replay[k]=z
                            else:replay.pop(k,None)
                        ops+=len(rows[idx])
                    if replay!=row:raise RuntimeError("Witness replay mismatch")
                    witnesses.append({"kind":"residual" if lead in residual else "candidate_relation",
                                      "normal":encode(row),"trace":sorted(trace.items()),"sampled_replay":True})
                break
            pr,pt=piv[lead];c=row[lead]
            for dst,src in ((row,pr),(trace,pt)):
                for k,v in src.items():
                    z=(dst.get(k,0)-c*v)%prime
                    if z:dst[k]=z
                    else:dst.pop(k,None)
                ops+=len(src)
    nr=len(set(piv)&nuisance);rr=len(set(piv)&residual);mr=len(set(piv)&masters)
    return {"full_rank":len(piv),"nuisance_rank":nr,"nuisance_residual_rank":nr+rr,
            "residual_relation_rank":rr,"candidate_relation_rank":mr,
            "nuisance_columns":len(nuisance),"residual_columns":len(keys&residual),
            "master_columns":len(keys&masters),"dependent_rows":len(rows)-len(piv),
            "witnesses":witnesses,"ops":ops,"stored_terms":terms}

def run():
    start=time.monotonic()
    def guard():
        j.check_host()
        if time.monotonic()-start>=540:raise TimeoutError("Projection budget")
    b.r.check_pins({str(SOURCE):SHA});src=b.v.load(SOURCE)
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_NUISANCE_FRONTIER_NOT_RETENTION" and src["stop"]=="nuisance_screen_complete" and src["screen_matrix_mutated"] is False and src["symmetry_rank"]==[20,20] and src["auxiliary_stats_committed"] and all(x["rank"]==8786 for x in src["unfinished_auxiliary"]),"Source scope")
    b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Boundary pin")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residuals=[set(tuple(k) for x in src["symmetry_residuals"] for k,v in x["normal"][lane])-masters for lane in range(2)]
    b.v.require(len(masters)==63 and residuals[0]==residuals[1] and len(residuals[0])==20,"Coordinate scope")
    residual=residuals[0];entries=src["screened_rows"]
    refs=[(tuple(x["seed"]),tuple(x["operator"])) for x in entries]
    b.v.require(len(refs)==len(set(refs))==256,"Unique source scope")
    committed={(tuple(x["seed"]),tuple(x["operator"])) for x in src["sources"]+src["direct_records"]}
    committed.update((tuple(k),tuple(ij)) for n in ("extra_sources","unfinished_pool") for k,ij in src[n])
    b.v.require(not set(refs)&committed,"Source overlap")
    result=[]
    for lane,pt in enumerate(p.old.POINTS):
        prime=pt[0];rows=[]
        for x in entries:
            guard();raw=x["normal"][lane];row={tuple(k):v for k,v in raw}
            b.v.require(len(row)==len(raw) and all(len(k)==12 and isinstance(v,int) and 0<v<prime for k,v in row.items()),"Canonical modular row")
            rows.append(row)
        item=project(rows,masters,residual,prime,guard);item["point"]=list(pt)
        result.append(item)
        print("VP05_NUISANCE_PROJECTION_LANE",json.dumps({k:v for k,v in item.items() if k!="witnesses"}),flush=True)
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_NUISANCE_PROJECTION_NOT_RETENTION","lanes":result,"source_refs":[[list(k),list(ij)] for k,ij in refs],"masters":[list(k) for k in sorted(masters)],"residual":[list(k) for k in sorted(residual)],"matrix_mutated":False,"exact_source_replay":False,"promotion_ready":False,"full_closure_proven":False,"evidence":pins})
    print("VP05_NUISANCE_PROJECTION_REPORT",str(path),flush=True)
    print("VP05_STAGE5_NUISANCE_PROJECTION_NOT_RETENTION",json.dumps({"residual_relation_rank":[x["residual_relation_rank"] for x in result],"candidate_relation_rank":[x["candidate_relation_rank"] for x in result],"elapsed_s":round(time.monotonic()-start,2)}),flush=True)

def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
