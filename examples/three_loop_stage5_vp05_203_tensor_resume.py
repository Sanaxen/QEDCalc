"""Resource-guarded native exact replay of saved VP05 tensor equations.

No dimension cap. Keep earlier launchers and proof routines unchanged.
"""
import argparse,json,time,sys
from examples import three_loop_stage5_vp05_203_conditional_tensor as t
o=t.o;b=t.b;j=t.j;p=t.p;sp=t.sp
ROOT=t.ROOT.parent/"vp05_stage5_203_tensor_resume"
SOURCE=t.ROOT/"tensor_1797026247893613900.json"
SHA="8b7048221ce1d6a97d6802e15b214b9c2abfe471ed2cf4960e25090c6cdb70bd"

def run():
    st=time.monotonic()
    b.r.check_pins({str(SOURCE):SHA})
    src=b.v.load(SOURCE)
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA
    b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_203_TENSOR_INPUT_NOT_REDUCTION" and src["analytic_replay_verified"] and not src["production_inserted"],"Source scope")
    b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA and pins.get(str(t.g.SOURCE))==t.g.SHA,"Boundary/integration pins")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    integ=b.v.load(t.g.SOURCE)
    residuals=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in integ["lanes"]]
    targets={tuple(k) for k in src["targets"]}
    rows=[p.decode(r) for r in src["equations"]]
    cols=set().union(*(set(r) for r in rows))
    b.v.require(len(masters)==63 and len(residuals)==2 and residuals[0]==residuals[1] and len(residuals[0])==10 and not masters&residuals[0],"Protected scope")
    b.v.require(len(targets)==5 and targets<=residuals[0] and len(rows)==134 and len(cols)==1359 and len(src["certificates"])==12,"Receipt inventory")
    print("VP05_TENSOR_RESUME_START",json.dumps({"rows":len(rows),"columns":len(cols),"nonzero_terms":sum(map(len,rows)),"targets":len(residuals[0]),"fixed_matrix_cap":False}),flush=True)
    rules,unknown,known,rank,nrank=t.d.exact_solve(rows,masters)
    accepted={k:r for k,r in rules.items() if k in residuals[0]}
    b.v.require(not set(rules)&masters and all(set(r)<=masters for r in rules.values()),"Protected support")
    b.r.check_pins(pins)
    ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_TENSOR_RESUME_NOT_RETENTION","rank":rank,"unknown_rank":nrank,"rules":[[list(k),p.encode(r)] for k,r in sorted(accepted.items())],"all_rules":[[list(k),p.encode(r)] for k,r in sorted(rules.items())],"exact_algebra_replayed":True,"analytic_receipt_pinned":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    print("VP05_TENSOR_RESUME_REPORT",path,flush=True)
    print("VP05_STAGE5_203_TENSOR_RESUME_NOT_RETENTION",json.dumps({"rank":rank,"resolved":len(accepted),"targets":10,"elapsed_s":time.monotonic()-st}),flush=True)
if __name__=="__main__":run()
