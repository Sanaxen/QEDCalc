"""Exact conditional S4 subgroup averaging for undotted sector203 linear numerators."""
import json,time
from examples import three_loop_stage5_vp05_202_quadratic_integration as integ
q=integ.q;l=q.l;a=q.a;b=q.b;j=q.j;sp=q.sp;p=q.p
ROOT=integ.ROOT.parent/"vp05_stage5_203_linear"
SOURCE=integ.ROOT/"report_1796956567164938700.json"
SHA="c9dd41a655c68584315aa789730422158bcd1bebc45ed1f440bf5dca505b39d5"
BASE=(1,1,0,1,0,0,1,1,0,0,0,0)

def calculate(props,keys,masters,lower,deadline):
    center,original,lines,_=a.geometry(props)
    pp=a.s.polys(props);inverse=a.s.inverse_polys(props)
    extra=a.transform(pp[0],center)
    # The pair sum K=w+t is fixed; the complementary pair and w,t may swap.
    # Test the extra denominator exactly, rather than assuming all S4 maps.
    P,Q=a.old.MOM[3:]
    maps=[]
    for i,h,k,m in a.PERMS:
        mp=(lines[i],lines[k],lines[m],P,Q)
        if a.transform(extra,mp)==extra:maps.append(mp)
    if not maps:raise RuntimeError("Empty symmetry group")
    def average(poly):
        return sp.expand(sum(a.transform(poly,mp) for mp in maps)/len(maps))
    # Use only verified affine denominator-preserving maps.
    def evaluate(key):
        j.check_host()
        if time.monotonic()>deadline:raise TimeoutError("Linear budget")
        raw=sp.prod(pp[i]**(-n) for i,n in enumerate(key) if n<0)
        if tuple(max(n,0) for n in key)!=BASE:raise ValueError("Denominator scope")
        avg=average(a.transform(raw,center))
        rawback=a.transform(avg,original)
        pol=sp.Poly(sp.expand(rawback.subs(inverse,simultaneous=True)),*a.old.Y)
        rem=sp.Poly(sp.expand(pol.as_expr().subs(dict(zip(a.old.Y,pp)),simultaneous=True)-rawback),*a.old.X)
        if any(sp.cancel(c)!=0 for _,c in rem.terms()):raise RuntimeError("Polynomial replay")
        row={tuple(x-y for x,y in zip(BASE,mon)):sp.cancel(c) for mon,c in pol.terms() if c}
        out={}
        for k,c in row.items():a.add(out,lower.get(k,{k:sp.S.One}),c)
        return out,{"averaged":str(avg),"expanded":p.encode(row)}
    local=sorted(k for k in masters if j.cov.sector(k)==203 and sum(-n for n in k if n<0)<=1)
    base=[evaluate(k) for k in local];targets=[evaluate(k) for k in keys]
    columns=sorted(set().union(*(set(r) for r,_ in base+targets))-(masters-set(local)))
    mat=sp.Matrix([[r.get(k,0) for r,_ in base] for k in columns])
    result=[]
    for key,(row,cert) in zip(keys,targets):
        try:
            cs,params=mat.gauss_jordan_solve(sp.Matrix([row.get(k,0) for k in columns]))
        except ValueError:
            result.append({"target":list(key),"candidate_only":False,"normal":p.encode(row),"certificate":cert});continue
        cs=[sp.cancel(c.subs({x:0 for x in params})) for c in cs]
        remainder=l.moments.combine((1,row),*[(-c,r) for c,(r,_) in zip(cs,base)])
        out={k:c for k,c in zip(local,cs) if c};a.add(out,remainder,1)
        if not set(out)<=masters:raise RuntimeError("Candidate support")
        l.moments.require_equal(row,l.moments.combine(*[(c,r) for c,(r,_) in zip(cs,base)],(1,remainder)),"Moment replay")
        result.append({"target":list(key),"candidate_only":True,"row":p.encode(out),"certificate":cert,"coefficients":[str(c) for c in cs],"remainder":p.encode(remainder)})
    return {"records":result,"basis":[{"target":list(k),"row":p.encode(r),"certificate":c} for k,(r,c) in zip(local,base)],"maps":[[str(x) for x in mp] for mp in maps],"columns":[list(k) for k in columns]}

def run():
    st=time.monotonic();j.check_host();b.r.check_pins({str(SOURCE):SHA})
    src=b.v.load(SOURCE);pins=dict(src["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(src["status"]=="VP05_STAGE5_QUADRATIC_INTEGRATION_NOT_RETENTION" and src["analytic_replay_verified"] and len(src["exact_rules"])==6,"Source scope")
    rs=[{tuple(k) for k in x["symmetry_residuals"]["remaining_coordinates"]} for x in src["lanes"]]
    b.v.require(len(rs)==2 and rs[0]==rs[1] and len(rs[0])==14 and all(j.cov.sector(k)==203 for k in rs[0]),"Residual scope")
    keys=sorted(k for k in rs[0] if sum(-n for n in k if n<0)==1 and max(k)==1)
    b.v.require(len(keys)==3,"Linear scope")
    b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA,"Boundary pin")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    lower={tuple(x["target"]):p.decode(x["row"]) for x in src["exact_rules"]}
    b.v.require(len(masters)==63 and all(set(r)<=masters for r in lower.values()),"Candidate scope")
    props=a.old.build_family_spec("VP05_full").propagators
    b.v.require(a.old.digest(a.old.build_kernel(props))==a.f.e.b.c.PIN,"Kernel")
    result=calculate(props,keys,masters,lower,st+540)
    b.v.require(result==calculate(props,keys,masters,lower,st+540),"Replay")
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_203_LINEAR_NOT_RETENTION",**result,"analytic_replay_verified":True,"production_inserted":False,"full_closure_proven":False,"promotion_ready":False,"evidence":pins})
    for row in result["records"]:print("VP05_203_LINEAR_RULE",json.dumps(row),flush=True)
    print("VP05_203_LINEAR_REPORT",path,flush=True)
    print("VP05_STAGE5_203_LINEAR_NOT_RETENTION",json.dumps({"maps":len(result["maps"]),"candidate_only":sum(x["candidate_only"] for x in result["records"]),"targets":3,"elapsed_s":round(time.monotonic()-st,3)}),flush=True)
if __name__=="__main__":run()
