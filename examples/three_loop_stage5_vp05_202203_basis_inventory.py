"""Read-only inventory of protected candidates and sampled unresolved coordinates.
No inference of independence from the absence of sampled relations."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_nuisance_projection as q
j=q.j;b=j.b;cov=j.cov
ROOT=q.ROOT.parent/"vp05_stage5_202203_basis_inventory"
SOURCE=q.ROOT.parent/"vp05_stage5_202203_symmetry_joint"/"report_1796943832494898500.json"
SHA="f907087659c6f746654b2a56dc84c426b62b9fdd955a94832572b4f28629c266"

def shape(k):
    return {"sector":cov.sector(k),"positive_lines":[i+1 for i,v in enumerate(k) if v>0],
            "r":sum(max(0,v) for v in k),"s":sum(max(0,-v) for v in k),
            "dots":sum(max(0,v-1) for v in k)}

def describe(k):
    return {"integral":list(k),**shape(k)}

def inventory(boundary,src):
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(masters)==63,"Candidate count")
    local={k for k in masters if cov.sector(k) in (202,203)}
    b.v.require(collections.Counter(cov.sector(k) for k in local)=={202:3,203:4},"Local candidate scope")
    residuals=[set(tuple(k) for x in src["symmetry_residuals"] for k,v in x["normal"][lane])-masters for lane in range(2)]
    b.v.require(residuals[0]==residuals[1] and len(residuals[0])==20,"Residual scope")
    residual=residuals[0]
    gaps=boundary["s_remaining"]
    b.v.require(len(gaps)==len({x["sector"] for x in gaps})==14,"Mandatory scope")
    mandatory=[]
    for x in gaps:
        sec=x["sector"];keys={tuple(k) for k in x["candidate_targets"]}
        b.v.require(x["seed"]=="r8s6d2" and keys=={k for k in masters if cov.sector(k)==sec},"Mandatory membership")
        mandatory.append({"sector":sec,"targets":[describe(k) for k in sorted(keys)],"retention_proven":False})
    diagnostics=[]
    for rec in src["symmetry_checks"]:
        k=tuple(rec["target"])
        normals=[{tuple(h):v for h,v in lane} for lane in rec["normal"]]
        b.v.require(all(set(n)<=masters|residual for n in normals),"Diagnostic outside quotient")
        diagnostics.append({"target":describe(k),
            "master_support":[[list(h) for h in sorted(set(n)&masters)] for n in normals],
            "residual_support":[[list(h) for h in sorted(set(n)&residual)] for n in normals],
            "candidate_only":[set(n)<=masters for n in normals],
            "mandatory_sectors":[x["sector"] for x in mandatory if cov.sector(k)==x["sector"]]})
    b.v.require(len(diagnostics)==64 and len({tuple(x["target"]["integral"]) for x in diagnostics})==64,"Diagnostic scope")
    frontier=[]
    for k in sorted(residual):
        frontier.append({**describe(k),"diagnostic_hits":[sum(list(k) in x["residual_support"][lane] for x in diagnostics) for lane in range(2)]})
    return {"candidate_count":63,"local_candidates":[describe(k) for k in sorted(local)],
            "residual_coordinates":frontier,"mandatory":mandatory,"diagnostics":diagnostics,
            "direct_mandatory_diagnostic_overlap":sum(bool(x["mandatory_sectors"]) for x in diagnostics),
            "independence_proven":False,"full_closure_proven":False,"promotion_ready":False}

def run():
    st=time.monotonic()
    j.check_host()
    b.r.check_pins({str(SOURCE):SHA})
    src=b.v.load(SOURCE)
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA
    b.r.check_pins(pins)
    b.v.require(src["stop"]=="symmetry_joint_complete" and src["symmetry_rank"]==[20,20] and all(x["rank"]==8786 for x in src["unfinished_auxiliary"]),"Source scope")
    b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Boundary pin")
    boundary=b.v.load(j.s.lower.SOURCE)
    result=inventory(boundary,src)
    result.update({"status":"VP05_STAGE5_BASIS_INVENTORY_NOT_INDEPENDENCE","evidence":pins})
    for key in ("local_candidates","residual_coordinates","mandatory"):
        for row in result[key]:print("VP05_BASIS_"+key.upper(),json.dumps(row),flush=True)
    b.r.check_pins(pins);j.check_host();ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,result)
    print("VP05_BASIS_INVENTORY_REPORT",path,flush=True)
    print(result["status"],json.dumps({"local_candidates":len(result["local_candidates"]),"residuals":len(result["residual_coordinates"]),"mandatory_sectors":len(result["mandatory"]),"diagnostics":len(result["diagnostics"]),"direct_mandatory_diagnostic_overlap":result["direct_mandatory_diagnostic_overlap"],"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":
    run()
