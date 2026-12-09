"""Exact affine and linear numerator reduction of the pinned parent frontier."""
import json,time,itertools,collections
from examples import three_loop_stage5_vp05_202203_scalar_invariant as inv
s=inv.s;b=s.b;m=s.m;sp=s.sp;p=s.p;cov=s.cov
ROOT=inv.ROOT.parent/"vp05_stage5_202203_parent_affine"
SOURCE=inv.ROOT/"report_1796814584631840300.json"
SHA="fec4d3b7ad69471723d5ad181200204583b43df53f401c114cae5a0705fb3da2"
def linear_basis(key,props):
    # A numerator with one negative index is a linear polynomial in the
    # twelve scalar products. Use only an invertible exact coordinate basis.
    mom=[s.identity.f.a.momentum(x) for x in props]
    polys=[s.identity.polynomial(v,x.mass) for v,x in zip(mom,props)]
    variables=list(m.old.X)
    if len(variables)!=12:return None
    A=sp.Matrix(polys).jacobian(variables)
    if A.rows!=12 or A.cols!=12 or A.det()==0:return None
    offsets=sp.Matrix(polys)-A*sp.Matrix(variables)
    if any(sp.expand(x).has(*variables) for x in offsets):return None
    return mom,polys,variables,A.inv(),offsets.applyfunc(sp.expand)
def linear_images(src,base,props,deadline):
    if sum(-x for x in src if x<0)!=1:return
    data=linear_basis(src,props)
    if data is None:return
    mom,polys,variables,ai,offsets=data
    sl=s.identity.positive(src);dl=s.identity.positive(base)
    if len(sl)!=4 or len(dl)!=4:return
    loops=m.old.MOM[:3]
    A=sp.Matrix([mom[i] for i in sl]).jacobian(loops)
    if A.rank()!=3:return
    rows=next(r for r in itertools.combinations(range(4),3) if A[list(r),:].det()!=0)
    bi=A[list(rows),:].inv()
    shifts=[sp.expand(mom[i]-sum(A[j,k]*loops[k] for k in range(3))) for j,i in enumerate(sl)]
    ni=next(i for i,x in enumerate(src) if x<0)
    for perm in itertools.permutations(dl):
        if any((props[i].mass,src[i])!=(props[j].mass,base[j]) for i,j in zip(sl,perm)):continue
        for signs in itertools.product((-1,1),repeat=4):
            if time.monotonic()>=deadline:return
            mapping=(bi*sp.Matrix([signs[r]*mom[perm[r]]-shifts[r] for r in rows])).applyfunc(sp.expand)
            det=mapping.jacobian(loops).det()
            if abs(det)!=1:continue
            sub=dict(zip(loops,mapping))
            if any(sp.expand(mom[i].subs(sub,simultaneous=True)-sign*mom[j])!=0 for i,j,sign in zip(sl,perm,signs)):continue
            expr=s.identity.polynomial(sp.expand(mom[ni].subs(sub,simultaneous=True)),props[ni].mass)
            grad=sp.Matrix([expr]).jacobian(variables)
            coeff=grad*ai
            constant=sp.expand(expr-(coeff*sp.Matrix(polys))[0])
            if constant.has(*variables):continue
            row={base:constant} if constant!=0 else {}
            for j,c in enumerate(coeff):
                if c==0:continue
                k=list(base);k[j]-=1;k=tuple(k)
                row[k]=row.get(k,0)+c
            row={k:sp.cancel(v) for k,v in row.items() if v!=0}
            yield row,{"mapping":[str(x) for x in mapping],"determinant":str(det),"source_lines":[i+1 for i in sl],"destination_lines":[i+1 for i in perm],"signs":list(signs),"numerator":str(expr),"coefficients":[str(x) for x in coeff],"constant":str(constant)}
def resolve(row,rules,candidates):
    out={}
    for k,c in row.items():
        if k in candidates:rr={k:sp.S.One}
        elif k in rules:rr=rules[k]
        else:return None
        for j,v in rr.items():out[j]=out.get(j,0)+c*v
    return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0}
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    report=b.v.load(SOURCE);pins.update(report["evidence"]);pins[str(SOURCE)]=SHA;b.r.check_pins(pins)
    b.v.require(report["status"]=="VP05_STAGE5_SCALAR_INVARIANT_NOT_RETENTION" and report["equivalent"] and report["integrated_rule_count"]==139,"Source scope")
    boundary=b.v.load(s.lower.SOURCE)
    b.v.require(pins.get(str(s.lower.SOURCE))==s.lower.SHA,"Boundary pin")
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidates")
    props=m.old.build_family_spec("VP05_full").propagators
    b.v.require(m.old.digest(m.old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    rules={tuple(k):s.lower.decode(v) for k,v in report["integrated_rules"]}
    b.v.require(len(rules)==139 and all(set(v)<=candidates for v in rules.values()),"Rules")
    count=s.joint.count_residuals(report["final_checks"],candidates)
    b.v.require({k:n for k,n in ((tuple(k),n) for k,n in report["remaining"])}==dict(count) and collections.Counter(cov.sector(k) for k in count)=={202:16,203:15},"Residual scope")
    new={};records=[];budget_stop=False
    for key in sorted(count,key=lambda k:(-count[k],k)):
        if time.monotonic()>deadline-20:budget_stop=True;break
        rr=None;proof=None
        try:
            for dst in sorted(candidates|set(rules)):
                if time.monotonic()>deadline-20:raise TimeoutError()
                if s.identity.signature(key,props)!=s.identity.signature(dst,props):continue
                match=s.identity.affine_match(key,dst,props,deadline-15)
                if match:
                    rr=resolve({dst:sp.S.One},rules,candidates);proof={"kind":"affine","certificate":match};break
            if rr is None and sum(-x for x in key if x<0)==1:
                bases={tuple(max(x,0) for x in k) for k in candidates|set(rules)}
                for base in sorted(bases):
                    if time.monotonic()>deadline-20:raise TimeoutError()
                    if s.identity.signature(key,props)!=s.identity.signature(base,props):continue
                    for row,cert in linear_images(key,base,props,deadline-15):
                        resolved=resolve(row,rules,candidates)
                        if resolved is not None:
                            rr=resolved;proof={"kind":"linear_numerator","base":list(base),"identity":p.encode(row),"certificate":cert};break
                    if rr is not None:break
        except TimeoutError:
            budget_stop=True;break
        if rr is not None:
            b.v.require(key not in candidates and set(rr)<=candidates,"Rule scope")
            s.lower.add(rules,key,rr,candidates);new[key]=rr
        rec={"target":list(key),"occurrences":count[key],"proof":proof,"remainder":p.encode(rr) if rr is not None else None}
        records.append(rec);print("VP05_PARENT_AFFINE",json.dumps(rec),flush=True)
    checks=s.prev.apply(report["final_checks"],new,candidates)
    remaining=s.joint.count_residuals(checks,candidates)
    ready=[sum(x["candidate_only"] and y["candidate_only"] for x,y in zip(checks[0][i:i+32],checks[1][i:i+32])) for i in (0,32)]
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_PARENT_AFFINE_NOT_RETENTION","records":records,"budget_stop":budget_stop,"integrated_rule_count":len(rules),"integrated_rules":[[list(k),p.encode(v)] for k,v in sorted(rules.items())],"new_rules":[[list(k),p.encode(v)] for k,v in sorted(new.items())],"remaining":[[list(k),n] for k,n in sorted(remaining.items())],"ready":ready,"final_checks":checks,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/f"report_{time.time_ns()}.json";cov.save_report(path,payload)
    print("VP05_PARENT_AFFINE_REPORT",str(path),flush=True)
    print(payload["status"],json.dumps({"verified":len(new),"integrated":len(rules),"residuals":len(remaining),"ready":ready,"budget_stop":budget_stop,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
