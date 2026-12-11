"""Exact high-degree cancellation audit on saved angular receipt."""
import json,time
from sympy.polys.matrices import DomainMatrix
from examples import three_loop_stage5_vp05_203_conditional_angular as g
o=g.o;b=g.b;j=g.j;p=g.p;sp=g.sp
SOURCE=g.ROOT/"angular_1797025336636126800.json"
SHA="a3de843d8a773bebbd94b691d90da0c4fd60247ceeab8e1fee2d4af0c954a75f"
ROOT=g.ROOT.parent/"vp05_stage5_203_angular_cancel"
def run():
    st=time.monotonic();j.check_host()
    b.r.check_pins({str(SOURCE):SHA});src=b.v.load(SOURCE)
    pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_203_ANGULAR_INPUT_NOT_REDUCTION" and src["analytic_replay_verified"] and not src["production_inserted"],"Source scope")
    rows=[p.decode(r) for r in src["equations"]]
    angular=[p.decode(x["equation"]) for x in src["certificates"]]
    baseline=[i for i,r in enumerate(rows) if r not in angular]
    cols=sorted(set().union(*(set(r) for r in rows)))
    high=[k for k in cols if o.degree(k)>2];low=[k for k in cols if k not in high];cols=high+low
    b.v.require(len(rows)==143 and len(cols)==346 and len(high)==68 and len(angular)==21 and len(baseline)==122,"Matrix scope")
    field=sp.QQ.frac_field(sp.Symbol("z"));idx={k:i for i,k in enumerate(cols)}
    A=DomainMatrix.from_dict_sympy(len(rows),len(cols),{i:{idx[k]:sp.sympify(v) for k,v in r.items()} for i,r in enumerate(rows)}).convert_to(field)
    H=A.extract(list(range(len(rows))),list(range(len(high))))
    N=H.transpose().nullspace()
    b.v.require(not N.matmul(H).to_dok(),"High-degree kernel replay")
    B=N.matmul(A)
    b.v.require(all(c>=len(high) for _,c in B.to_dok()),"High-degree cancellation")
    C=B.extract(list(range(N.shape[0])),list(range(len(high),len(cols))))
    A0=A.extract(baseline,list(range(len(high),len(cols))))
    b.v.require(all(c>=len(high) for r,c in A.to_dok() if r in baseline),"Baseline high terms")
    j.check_host();R,piv=C.rref(method="GJ");R0,piv0=A0.rref(method="GJ")
    # Compare canonical nonzero RREF rows, not merely equal ranks.
    same=piv==piv0 and R.to_dok()==R0.to_dok()
    b.v.require(same,"New low-degree span: review required")
    result={"status":"VP05_STAGE5_203_ANGULAR_CANCEL_NOT_RETENTION","high_rank":len(rows)-N.shape[0],"kernel_dimension":N.shape[0],"low_rank":len(piv),"baseline_rank":len(piv0),"same_rowspace":same,"kernel_certificate":[[[i,j],str(field.to_sympy(v))] for (i,j),v in sorted(N.to_dok().items())],"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    b.r.check_pins(pins);j.check_host();ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json";j.cov.save_report(path,result)
    print("VP05_203_ANGULAR_CANCEL_REPORT",path,flush=True)
    print("VP05_STAGE5_203_ANGULAR_CANCEL_NOT_RETENTION",json.dumps({k:result[k] for k in ("high_rank","kernel_dimension","low_rank","baseline_rank","same_rowspace")}),flush=True)
if __name__=="__main__":run()
