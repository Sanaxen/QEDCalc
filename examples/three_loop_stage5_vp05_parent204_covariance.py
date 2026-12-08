"""Exact conditional tensor averaging for the four-line vacuum sector 204.

At fixed w, u and v are independent equal-mass bubbles. Average their
transverse tensors, then average w against external p,q. This diagnostic
first proves the centered denominator structure and extracts exact symmetry
relations; no unsupported tensor recurrence is assumed.
"""
import argparse, itertools, time, shutil, json
from examples import three_loop_stage5_vp05_parent204_shell10 as prior
from examples import three_loop_vp05_residual_structure as structure
b=prior.b
sp=b.sp;old=b.old
ROOT=prior.ROOT.parent/"vp05_stage5_parent204_covariance"
SOURCE=prior.ROOT/"summary.json"
SHA="c1c561d9d4aa03afc2bfcea9cf60494f7419483dce8aa0e59dcb1f3b6e252840"

def centered(props):
    k,l,r,p,q=old.MOM
    # New variables are represented by k,l,r = w,u,v.
    mapping=sp.Matrix([k,l+p,r])
    moms=[sp.expand(b.f.a.momentum(x).subs(dict(zip(old.MOM[:3],mapping)),simultaneous=True)) for x in props]
    expected={2:k+l,3:l,6:r,7:r+k}
    if abs(mapping.jacobian(old.MOM[:3]).det())!=1 or any(props[i].mass!="m2" or sp.expand(moms[i]**2-x**2)!=0 for i,x in expected.items()):
        raise ValueError("Centered sector204 denominator mismatch")
    return mapping,moms

def pairings(items):
    if not items:
        yield ();return
    for j in range(1,len(items)):
        for rest in pairings(items[1:j]+items[j+1:]):
            yield ((items[0],items[j]),)+rest

def isotropic_moment(a,c,w2,pp,pq,qq,dim):
    # Average (w.p)^a (w.q)^c over directions of w.
    n=a+c
    if n%2:return sp.S.Zero
    return sp.cancel(w2**(n//2)*sum(sp.prod((pp if i==j==0 else qq if i==j==1 else pq) for i,j in pairs) for pairs in pairings((0,)*a+(1,)*c))/sp.prod(dim+2*j for j in range(n//2)))

def average_external(poly,dimension):
    # Integrate the common global rotation of k,l,r only in the
    # one-vector numerator case; multivector external tensors deliberately
    # remain unsupported until a conditional bubble projector is audited.
    pp,pq,qq=old.dot(3,3),old.dot(3,4),old.dot(4,4)
    xkp,xkq=old.dot(0,3),old.dot(0,4)
    forbidden=[old.dot(i,j) for i in (1,2) for j in (3,4)]
    if poly.free_symbols&set(forbidden):return None
    result=0
    for (a,c),coef in sp.Poly(poly,xkp,xkq).terms():
        result+=coef*isotropic_moment(a,c,old.dot(0,0),pp,pq,qq,dimension)
    return sp.cancel(result)

def run(hours):
    deadline=time.monotonic()+hours*3600
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError("Covariance budget")
        if shutil.disk_usage(ROOT.parent).free<b.r.FLOOR:raise RuntimeError("Disk reserve")
        b.f.e.b.a.memory()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    source=b.v.load(SOURCE);pins.update(source["evidence"]);b.r.check_pins(pins)
    prepath=b.c.AUDIT_DIR/b.s.stop.s.l.REPORT
    b.v.require(b.v.digest(prepath)==b.s.stop.s.l.SHA,"Preflight")
    pre=b.v.load(prepath);pins[str(prepath)]=b.s.stop.s.l.SHA
    b.v.require(b.v.digest(b.c.DEFERRED_PATH)==pre["ledger_sha256"],"Ledger")
    pins[str(b.c.DEFERRED_PATH)]=pre["ledger_sha256"]
    candidates={b.gap.indices(x) for x in pre["candidate_masters"]}
    b.v.require(len(candidates)==63 and b.s.BASE in candidates,"Candidates")
    checks=[{"point":list(pt),"targets":t} for pt,t in zip(old.POINTS,source["trials"])]
    residual=sorted(b.inv.residuals(checks,candidates))
    b.v.require(len(residual)==7 and all(b.gap.sector(k)==204 for k in residual),"Residual scope")
    spec=old.build_family_spec("VP05_full");props=spec.propagators
    b.v.require(old.digest(old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    mapping,moms=centered(props)
    polys=[structure.r.polynomial(m,x.mass) for m,x in zip(moms,props)]
    # Invert the centered full quadratic basis for returning averaged
    # polynomials to original integral indices.
    mat=sp.Matrix([[p.coeff(x) for x in old.X] for p in polys])
    const=sp.Matrix([p.subs(dict.fromkeys(old.X,0)) for p in polys])
    sol=mat.inv()*(sp.Matrix(old.Y)-const)
    inverse=dict(zip(old.X,sol))
    b.v.require(all(sp.expand(p.subs(inverse,simultaneous=True)-y)==0 for p,y in zip(polys,old.Y)),"Centered inverse")
    k,l,r,p,q=old.MOM
    transforms=[
        ("swap_bubbles",[k,r,l]),
        ("reflect_u",[k,-l-k,r]),
        ("reflect_v",[k,l,-r-k]),
        ("global_inversion",[-k,-l,-r])]
    lines=(2,3,6,7);base=b.s.BASE
    verified=[]
    for name,vec in transforms:
        sub=dict(zip(old.MOM[:3],vec))
        moved=[sp.expand(moms[i].subs(sub,simultaneous=True)**2) for i in lines]
        b.v.require(sorted(map(str,moved))==sorted(str(sp.expand(moms[i]**2)) for i in lines) and abs(sp.Matrix(vec).jacobian(old.MOM[:3]).det())==1,"Symmetry denominator check")
        verified.append({"name":name,"map":list(map(str,vec))})
    ROOT.mkdir(exist_ok=True)
    results=[]
    for ex in sorted(set(residual)|set(b.s.pilot_targets())):
        guard()
        numerator=sp.prod(polys[i]**(-a) for i,a in enumerate(ex) if a<0).expand()
        avg=average_external(numerator,old.D)
        item={"integral":list(ex),"centered_numerator":str(numerator),"global_one_vector_projection_supported":avg is not None,"symmetry_equations":[]}
        variants=[(name,[structure.r.polynomial(sp.expand(m.subs(dict(zip(old.MOM[:3],vec)),simultaneous=True)),prop.mass) for m,prop in zip(moms,props)]) for name,vec in transforms]
        for name,pp in variants:
            guard()
            # Substitute each affine scalar-product expression before
            # expanding the product in the original propagator basis.
            mapped=[sp.expand(x.subs(inverse,simultaneous=True)) for x in pp]
            polynomial=sp.Poly(sp.prod(mapped[i]**(-a) for i,a in enumerate(ex) if a<0),*old.Y)
            row={tuple(x-y for x,y in zip(base,mon)):-coef for mon,coef in polynomial.terms() if coef}
            row[ex]=row.get(ex,0)+1
            row={x:sp.cancel(c) for x,c in row.items() if c}
            item["symmetry_equations"].append({"map":name,"equation":b.p.encode(row),"terms":len(row)})
        if avg is not None:
            poly=sp.Poly(sp.cancel(avg.subs(inverse,simultaneous=True)),*old.Y)
            expanded={tuple(x-y for x,y in zip(base,mon)):coef for mon,coef in poly.terms() if coef}
            item["projected_expansion"]=b.p.encode(expanded)
        path=ROOT/("integral%02d.json"%len(results))
        pins[str(path)]=b.s.common.save(path,item);results.append(item)
        print("VP05_COVARIANCE_TARGET",json.dumps({"integral":list(ex),"projection":avg is not None,"symmetry_terms":[x["terms"] for x in item["symmetry_equations"]]}),flush=True)
    b.r.check_pins(pins)
    payload={"status":"VP05_SECTOR204_COVARIANCE_STRUCTURE_NOT_CLOSURE","source_sha256":SHA,"propagators":[[x.momentum,x.mass] for x in props],"centered_mapping":list(map(str,mapping)),"centered_momenta":list(map(str,moms)),"symmetries":verified,"results":results,"evidence":pins,"full_closure_proven":False}
    b.s.common.save(ROOT/"summary.json",payload)
    print(payload["status"],flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--hours",type=float,default=2);args=ap.parse_args()
    if not 0<args.hours<=2:ap.error("Budget <=2h")
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={b.s.stop.F},"Registry scope")
        run(args.hours)
if __name__=="__main__":main()
