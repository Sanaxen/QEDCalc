"""Extend sector203 affine symmetry by external reflection p -> -p-q.
The external Gram matrix is preserved: p^2=1, p.q=-z/2.
Only accept maps preserving the full active denominator multiset.
"""
import json,time
from examples import three_loop_stage5_vp05_203_linear_joint as joint
s=joint.s;a=s.a;b=s.b;j=s.j;sp=s.sp;p=s.p
ROOT=joint.ROOT.parent/"vp05_stage5_203_linear_external"
SOURCE=joint.ROOT/"report_1796958942551544100.json"
SHA="b94b3290dc82181aae1c9c8d34c5eb67fdce1b0a403433d16badc2d7a0b1f955"

def maps(props):
    center,original,lines,_=a.geometry(props)
    P,Q=a.old.MOM[3:]
    pp=a.s.polys(props)
    active=[a.transform(pp[i],center) for i,n in enumerate(s.BASE) if n>0]
    out=[]
    for ext in ((P,Q),(-P-Q,Q),(P+Q,-Q),(-P,-Q)):
        if any(sp.cancel(a.product(ext[i],ext[k])-a.product((P,Q)[i],(P,Q)[k]))!=0 for i,k in ((0,0),(0,1),(1,1))):raise RuntimeError("External Gram")
        for sign in (1,-1):
            if sign*Q!=ext[1]:continue
            for i,h,k,m in a.PERMS:
                mp=(sign*lines[i],sign*lines[k],sign*lines[m],*ext)
                if abs(sp.Matrix(mp[:3]).jacobian(a.old.MOM[:3]).det())!=1:continue
                images=[a.transform(x,mp) for x in active]
                if sorted(map(str,images))!=sorted(map(str,active)):continue
                out.append(mp)
    return center,original,out

def calculate(props,keys,lower,deadline):
    center,original,mm=maps(props)
    pp=a.s.polys(props);inverse=a.s.inverse_polys(props)
    rows=[];certs=[]
    for key in keys:
        raw=sp.prod(pp[i]**(-n) for i,n in enumerate(key) if n<0)
        centered=a.transform(raw,center)
        for mp in mm:
            j.check_host()
            if time.monotonic()>deadline:raise TimeoutError("External symmetry budget")
            image=a.transform(a.transform(centered,mp),original)
            pol=sp.Poly(sp.expand(image.subs(inverse,simultaneous=True)),*a.old.Y)
            rem=sp.Poly(sp.expand(pol.as_expr().subs(dict(zip(a.old.Y,pp)),simultaneous=True)-image),*a.old.X)
            if any(sp.cancel(c)!=0 for _,c in rem.terms()):raise RuntimeError("Polynomial replay")
            expanded={tuple(x-y for x,y in zip(s.BASE,mon)):sp.cancel(c) for mon,c in pol.terms() if c}
            row={key:sp.S.One}
            for h,c in expanded.items():a.add(row,lower.get(h,{h:sp.S.One}),-c)
            if row:
                rows.append(row);certs.append({"target":list(key),"mapping":[str(x) for x in mp],"expanded":p.encode(expanded),"equation":p.encode(row)})
    return mm,rows,certs

def run():
    st=time.monotonic();deadline=st+540
    j.check_host();b.r.check_pins({str(SOURCE):SHA})
    src=b.v.load(SOURCE);pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_203_LINEAR_JOINT_NOT_RETENTION" and src["analytic_replay_verified"] and src["rank"]==src["unknown_rank"]==3 and len(src["unknowns"])==4,"Joint scope")
    b.v.require(pins.get(str(s.SOURCE))==s.SHA and pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Source pins")
    base=b.v.load(s.SOURCE);boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    residual={tuple(k) for k in base["lanes"][0]["symmetry_residuals"]["remaining_coordinates"]}
    lower={tuple(x["target"]):p.decode(x["row"]) for x in base["exact_rules"]}
    oldpath=joint.pa.ROOT/"report_1796816194363796400.json"
    b.v.require(str(oldpath) in pins and len(masters)==63 and len(residual)==14,"Scope")
    for k,v in b.v.load(oldpath)["integrated_rules"]:
        k=tuple(k);r=joint.pa.s.lower.decode(v)
        b.v.require(set(r)<=masters,"Lower support")
        if k in lower:s.l.moments.require_equal(lower[k],r,"Overlap")
        else:lower[k]=r
    keys=sorted(tuple(k) for k in src["unknowns"])
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    original=[p.decode(r) for r in src["equations"]]
    mm,rows,certs=calculate(props,keys,lower,deadline)
    mm2,rows2,certs2=calculate(props,keys,lower,deadline)
    b.v.require((mm,rows,certs)==(mm2,rows2,certs2),"Replay")
    rules,unknown,known,rank,nrank=joint.solve(original+rows,masters)
    b.v.require(rank==nrank,"Candidate-only relation requires review")
    accepted={k:r for k,r in rules.items() if k in residual}
    b.r.check_pins(pins);j.check_host();ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_LINEAR_EXTERNAL_NOT_RETENTION","maps":[[str(x) for x in mp] for mp in mm],"certificates":certs,"equations":[p.encode(r) for r in original+rows],"unknowns":[list(k) for k in unknown],"rank":rank,"unknown_rank":nrank,"rules":[[list(k),p.encode(r)] for k,r in sorted(accepted.items())],"analytic_replay_verified":True,"production_inserted":False,"promotion_ready":False,"full_closure_proven":False,"evidence":pins})
    print("VP05_203_LINEAR_EXTERNAL_REPORT",path,flush=True)
    print("VP05_STAGE5_203_LINEAR_EXTERNAL_NOT_RETENTION",json.dumps({"maps":len(mm),"rank":rank,"unknowns":len(unknown),"resolved":len(accepted),"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
