"""Exact joint elimination of sector203 symmetry relations, with lower-rule replay."""
import json,time
from examples import three_loop_stage5_vp05_203_linear as s
from examples import three_loop_stage5_vp05_202203_parent_affine as pa
a=s.a;b=s.b;j=s.j;sp=s.sp;p=s.p
ROOT=s.ROOT.parent/"vp05_stage5_203_linear_joint"
SOURCE=s.ROOT/"report_1796957431320099300.json"
SHA="22555aee85a43eaf881fc5406c0f2a35a15a20e67943fc6a1a4203103476c92f"

def solve(rows,masters):
    unknown=sorted(set().union(*(set(r) for r in rows))-masters)
    known=sorted(set().union(*(set(r) for r in rows))&masters)
    cols=unknown+known
    matrix=sp.Matrix([[r.get(k,0) for k in cols] for r in rows])
    reduced,pivots=matrix.rref()
    rules={}
    for i,c in enumerate(pivots):
        if c>=len(unknown):continue
        if any(reduced[i,h]!=0 for h in range(len(unknown)) if h!=c):continue
        rules[unknown[c]]={k:sp.cancel(-reduced[i,h]) for h,k in enumerate(cols) if h>=len(unknown) and reduced[i,h]!=0}
    # Independently verify row-space membership of every extracted equation.
    for k,row in rules.items():
        eq=sp.Matrix([[int(h==k)-row.get(h,0) for h in cols]])
        if matrix.col_join(eq).rank()!=matrix.rank():raise RuntimeError("Exact row replay")
    return rules,unknown,known,matrix.rank(),matrix[:,:len(unknown)].rank()

def run():
    st=time.monotonic();deadline=st+540
    j.check_host();b.r.check_pins({str(SOURCE):SHA})
    receipt=b.v.load(SOURCE);pins=dict(receipt["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(receipt["status"]=="VP05_STAGE5_203_LINEAR_NOT_RETENTION" and receipt["analytic_replay_verified"] and len(receipt["records"])==3,"Receipt")
    b.v.require(pins.get(str(s.SOURCE))==s.SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Source pins")
    src=b.v.load(s.SOURCE);boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residual={tuple(k) for k in src["lanes"][0]["symmetry_residuals"]["remaining_coordinates"]}
    b.v.require(len(masters)==63 and len(residual)==14,"Scope")
    lower={tuple(x["target"]):p.decode(x["row"]) for x in src["exact_rules"]}
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    keys=sorted(tuple(x["target"]) for x in receipt["records"])
    replay=s.calculate(props,keys,masters,lower,deadline)
    b.v.require(all(replay[k]==receipt[k] for k in ("records","basis","maps","columns")),"Symmetry replay")
    # Reuse exact integrated-rule inventory from a pinned earlier receipt.
    oldpath=pa.ROOT/"report_1796816194363796400.json"
    b.v.require(str(oldpath) in pins,"Prior rule pin")
    old=b.v.load(oldpath)
    for k,v in old["integrated_rules"]:
        k=tuple(k);r=pa.s.lower.decode(v)
        b.v.require(set(r)<=masters,"Prior support")
        if k in lower:s.l.moments.require_equal(lower[k],r,"Rule overlap")
        else:lower[k]=r
    rows=[]
    for rec in replay["records"]:
        k=tuple(rec["target"])
        row={k:sp.S.One}
        for h,c in p.decode(rec["certificate"]["expanded"]).items():
            a.add(row,lower.get(h,{h:sp.S.One}),-c)
        rows.append(row)
    rules,unknown,known,rank,nrank=solve(rows,masters)
    b.v.require(rank==nrank,"Unexpected candidate-only relation; review")
    accepted={k:r for k,r in rules.items() if k in residual}
    b.r.check_pins(pins);j.check_host();ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_LINEAR_JOINT_NOT_RETENTION","equations":[p.encode(r) for r in rows],"unknowns":[list(k) for k in unknown],"rank":rank,"unknown_rank":nrank,"rules":[[list(k),p.encode(r)] for k,r in sorted(accepted.items())],"analytic_replay_verified":True,"production_inserted":False,"promotion_ready":False,"full_closure_proven":False,"evidence":pins})
    print("VP05_203_LINEAR_JOINT_REPORT",path,flush=True)
    print("VP05_STAGE5_203_LINEAR_JOINT_NOT_RETENTION",json.dumps({"rank":rank,"unknowns":len(unknown),"resolved":len(accepted),"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
