"""Exact replay of the 15 original mandatory BASE IBPs, not retention proof."""
import json,time
from examples import three_loop_stage5_vp05_parent204_coverage as cov
dot=cov.dot;b=cov.b;sp=cov.sp;old=cov.old;shell=cov.shell
r=dot.r;d=r.d;z=r.z;t,A,B,C,E=r.t,r.A,r.B,r.C,r.E
ROOT=cov.ROOT.parent/"vp05_stage5_parent204_mandatory"
SOURCE=cov.ROOT/"summary.json"
SHA="21fd40eb97cc6fb1fc7337cee61a73620598dbc0b068752c7c46cbdea0867e12"
BASE=shell.BASE;MASTER=b.f.a.CAND
SLOTS=(4,2,3,6,7)
def reflect_linear(poly,key):
    """Use the undotted bubble's verified reflection before radial projection."""
    if cov.sector(key)!=204 or cov.degree(key)!=(1,1):
        raise ValueError("Linear single-dot scope")
    uv=old.dot(1,2);uw=old.dot(0,1);vw=old.dot(0,2)
    variables=[old.dot(i,j) for i in range(3) for j in range(i,3)]
    p=sp.Poly(poly,*variables)
    if p.total_degree()>1:
        raise ValueError("Nonlinear internal numerator")
    # For a dot in A/B, reflect v -> -v-w. Otherwise reflect u.
    # dot.verify_geometry checks these unit-Jacobian denominator permutations.
    cross=-uw/2 if key[2]==2 or key[3]==2 else -vw/2
    return sp.expand(poly.subs(uv,cross))

def projected_terms(poly,key):
    # Linear numerator after global rotation, then conditional bubble average.
    # For the present scope only a polynomial in the five radial/line variables
    # is allowed; no inverse t or unresolved transverse invariant is discarded.
    out={}
    for mon,c in sp.Poly(poly,t,A,B,C,E).terms():
        if sum(mon)>1 or c.free_symbols-{d,z}:raise ValueError("Projection scope")
        ex=list(max(x,0) for x in key)
        for i,power in zip(SLOTS,mon):ex[i]-=power
        ex=tuple(ex);out[ex]=out.get(ex,0)+c
    return {k:sp.cancel(v) for k,v in out.items() if v!=0}
def run():
    start=time.monotonic()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    b.v.require(data["status"]=="VP05_SECTOR204_COVERAGE_NOT_CLOSURE","Coverage scope")
    saved=[x for x in data["checks"] if tuple(x["seed"])==BASE]
    missing={tuple(k) for x in saved for k in x["missing"]}
    b.v.require(len(saved)==15 and len(missing)==20,"Mandatory dependency scope")
    b.v.require(sum(cov.sector(k)==204 for k in missing)==11,"Parent dependency scope")
    b.v.require(all(x["targets"]==[list(BASE)] for x in data["mandatory_lists"] if x["present"]),"Mandatory target")
    props=old.build_family_spec("VP05_full").propagators;kernel=old.build_kernel(props)
    b.v.require(old.digest(kernel)==b.f.e.b.c.PIN and len(kernel)==15,"Kernel")
    dot.verify_geometry(props)
    _,moms=r.m.cov.centered(props)
    polys=[r.m.cov.structure.r.polynomial(v,p.mass) for v,p in zip(moms,props)]
    common=shell.common
    deadline=start+540
    reducers={sec:b.f.Reducer(props,sec,deadline) for sec in common.SECTORS if sec!=69}
    # Compare actual basis maps with the already pinned pilot and extension.
    pilot=b.v.load(b.a.PILOT)
    b.v.require(str(b.a.PILOT) in pins,"Pilot evidence")
    extpath=common.ROOT/"extension.json"
    b.v.require(str(extpath) in pins,"Extension evidence")
    ext=b.v.load(extpath)
    maps={x["sector"]:x["map"] for x in ext["results"]}
    for sec,red in reducers.items():
        b.v.require(red.map in pilot["maps"] if sec in b.f.SECTORS else red.map==maps[sec],"Lower affine map")
    rows,dots=dot.rules(3)
    rules={BASE:{BASE:sp.S.One},MASTER:{MASTER:sp.S.One}}
    def radial(key):
        sec=cov.sector(key)
        if sec!=204:
            b.v.require(sec in reducers and common.kind(key)=="factorized","Unsupported lower integral")
            red=reducers[sec];b.a.begin_seed(red)
            return {MASTER:sp.cancel(red.reduce(key))}
        n=-key[4];degree,ndot=cov.degree(key)
        b.v.require(0<=n<=3 and degree==n and ndot in (0,1),"Unsupported radial integral")
        vals=(rows if ndot==0 else dots)[n]
        return dict(zip((BASE,MASTER),vals))
    for n in range(2):
        for i in (2,3,6,7):
            k=list(BASE);k[i]=2;k[4]=-n
            cov.add_rule(rules,tuple(k),radial(tuple(k)))
    # Coverage's missing set excludes previously known keys; replay needs the
    # union of all raw-row keys, not just the missing subset.
    required={tuple(k) for item in saved for k,v in item['raw']}
    results=[];reused=[]
    for key in sorted(required-set(rules)):
        sec=cov.sector(key);projected=None;terms=None
        if sec!=204:vals=radial(key)
        else:
            b.v.require(cov.degree(key)==(1,1),"Linear single-dot scope")
            numerator=sp.expand(sp.prod(p**(-x) for p,x in zip(polys,key) if x<0))
            projected=r.internal_average(reflect_linear(r.global_average(numerator),key))
            terms=projected_terms(projected,key)
            vals={}
            for k,c in terms.items():
                for mk,v in radial(k).items():vals[mk]=vals.get(mk,0)+c*v
        cov.add_rule(rules,key,vals)
        item={"integral":list(key),"projected":None if projected is None else str(projected),"projected_terms":None if terms is None else shell.p.encode(terms),"remainder":shell.p.encode(rules[key])}
        (results if key in missing else reused).append(item)
        print("VP05_MANDATORY_RULE" if key in missing else "VP05_MANDATORY_REBUILT_RULE",json.dumps(item),flush=True)
    b.v.require(len(results)==20 and required<=set(rules),"Full raw-row coverage")
    # Cross-check all relevant previously audited exact rules, rather than
    # assuming the newly recomputed coefficients are consistent.
    ap=cov.audit.ROOT/"audit.json"
    b.v.require(pins.get(str(ap))==cov.AUDIT_SHA,"Prior audit pin")
    ad=b.v.load(ap);overlap=0
    for i,item in enumerate(ad["results"]):
        key=tuple(item["target"])
        if key not in required:continue
        path=cov.audit.PROOFS/f"target{i:02d}.json"
        b.v.require(pins.get(str(path))==item["certificate_sha256"],"Certificate pin")
        cert=b.v.load(path)
        b.v.require(tuple(cert["target"])==key and item["exact_identity_verified"] is True,"Certificate scope")
        cov.add_rule(rules,key,{tuple(k):sp.sympify(v) for k,v in cert["remainder"]})
        overlap+=1
    checks=[]
    for item in saved:
        ij=tuple(item["operator"]);raw=shell.q.exact_row(BASE,kernel[ij],*ij)
        b.v.require(shell.p.encode(raw)==item["raw"],"Original IBP source mismatch")
        rem,unknown=cov.replay(raw,rules)
        b.v.require(not unknown and not rem,"Mandatory exact IBP mismatch "+str((ij,unknown,rem)))
        checks.append({"operator":list(ij),"raw":item["raw"],"exact_pass":True})
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_SECTOR204_MANDATORY_IBP_NOT_CLOSURE","results":results,"rebuilt_known_rules":reused,"required_keys":len(required),"prior_exact_overlap":overlap,"checks":checks,"full_closure_proven":False,"evidence":pins}
    cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"resolved":len(results),"rebuilt_known":len(reused),"required_keys":len(required),"prior_exact_overlap":overlap,"exact_pass":len(checks),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
