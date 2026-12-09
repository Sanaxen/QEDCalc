"""Inverse radial audit and U elimination; bounded 195-row replay, not closure."""
import json,time
from examples import three_loop_stage5_vp05_parent204_double_replay as replay
m=replay.m;dd=replay.dd;b=m.b;sp=m.sp;d=m.d;t=m.t;A,B=m.A,m.B
BASE,MASTER=m.BASE,m.MASTER
ROOT=replay.ROOT.parent/"vp05_stage5_parent204_inverse_radial"
SOURCE=replay.ROOT/"summary.json"
SHA="25f285839f3b003c6679d296f6a3436787e050f982714e2e192a2b710d70cc93"
SLOTS=(2,3,6,7)
def inverse_rules():
    # Bbubble = B(t), Cbubble = one dot, T=A2.
    # u divergence and dimensional scaling, then two radial divergences.
    F,G,T=sp.symbols("F G T")
    raw=d-2*(B+1)/B-(A+B+2-t)/A
    canonical=d-3-2/B-(2-t)/A-B/A
    if sp.cancel(raw-canonical)!=0:raise ValueError("Local IBP algebra")
    # (4-t)G=(d-3)F-T; 2t F'=(d-4)F-4G.
    deriv=sp.cancel(((d-4)*F-4*((d-3)*F-T)/(4-t))/(2*t))
    if sp.cancel(t*(t-4)*deriv-(((d-4)*t/2+2)*F-2*T))!=0:
        raise ValueError("Bubble derivative")
    weight=(t-4)/t
    div=sp.cancel(d*weight*F+2*t*sp.diff(weight,t)*F+2*t*weight*deriv)
    expected=(2*d-4)*F-4*(d-3)*F/t-4*T/t
    if sp.cancel(div-expected)!=0:raise ValueError("L inverse divergence")
    div2=sp.cancel(d*weight*F**2+2*t*sp.diff(weight,t)*F**2+4*t*weight*F*deriv)
    expected2=(3*d-8)*F**2-4*(d-4)*F**2/t-8*T*F/t
    if sp.cancel(div2-expected2)!=0:raise ValueError("J inverse divergence")
    # Integrate the two identities in DR. Integral of T/t is scaleless.
    # L0=A1^2, A2=(d-2)A1/2, M73=A1^3.
    L=sp.cancel((2*d-4)/(4*(d-3)))
    pinch=sp.cancel((d-2)*L/2)
    J=(sp.cancel((3*d-8)/(4*(d-4))),sp.cancel(-8*pinch/(4*(d-4))))
    return L,pinch,J,{"bubble_derivative":str(deriv),"L_divergence":str(div),"J_divergence":str(div2)}
def inverse_value(key,pinch,J):
    if len(key)!=12 or key[4]!=1 or any(key[i]!=0 for i in range(12) if i not in SLOTS+(4,)):
        raise ValueError("Inverse radial scope")
    a,b0,c,e=[key[i] for i in SLOTS]
    if (a,b0,c,e)==(1,1,1,1):return J
    pairs=((a,b0),(c,e))
    if sorted(pairs)==[(0,2),(1,1)] or any(sorted(p)==[0,2] and pairs[1-i]==(1,1) for i,p in enumerate(pairs)):
        # Shift isolated massive line by w if needed; A2 times L_-1.
        return (sp.S.Zero,pinch)
    if all(sorted(p)==[0,2] for p in pairs):
        # Two independent shifts leave A2^2 times integral dw/t, scaleless in DR.
        return (sp.S.Zero,sp.S.Zero)
    raise ValueError("Unsupported inverse radial pattern "+str(key))
def decode(items):
    return {tuple(k):sp.sympify(v,locals={"d":d,"z":m.z}) for k,v in items}
def clean(values):
    return {k:sp.cancel(v) for k,v in values.items() if sp.cancel(v)!=0}
def substitute(row,rules):
    out={}
    for k,c in row.items():
        for j,v in rules.get(k,{k:sp.S.One}).items():out[j]=out.get(j,0)+c*v
    return clean(out)
def solve_rows(checks,U,inverse):
    basis={BASE,MASTER,U};constraints=[];reduced=[]
    for i,item in enumerate(checks):
        row=substitute(decode(item["remainder"]),inverse)
        if not set(row)<=basis:raise ValueError("Unresolved remainder")
        if U in row:
            constraints.append({"row":i,"coefficient_U":str(row[U]),"solution":m.shell.p.encode(clean({k:-v/row[U] for k,v in row.items() if k!=U}))})
        elif row:raise ValueError("Nonzero remainder without U")
        reduced.append(row)
    if len(constraints)!=4:raise ValueError("Constraint count")
    solution=decode(constraints[0]["solution"])
    if any(clean({k:decode(c["solution"]).get(k,0)-solution.get(k,0) for k in (BASE,MASTER)}) for c in constraints):
        raise ValueError("Inconsistent U constraints")
    if any(substitute(row,{U:solution}) for row in reduced):raise ValueError("Final residual")
    return solution,constraints,reduced
def run():
    start=time.monotonic()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    b.v.require(data["status"]=="VP05_SECTOR204_DOUBLE_REPLAY_NOT_CLOSURE" and len(data["checks"])==180 and sum(x["parametric_pass"] for x in data["checks"])==172 and not data["constraints"],"Replay scope")
    U=tuple(data["unresolved_initial_integral"])
    # Recompute both prior reductions, requiring immutable reports to match.
    # Existing run() methods do not acquire a second controller lock.
    print("VP05_INVERSE_REPLAY_MANDATORY_BEGIN",flush=True);m.run()
    print("VP05_INVERSE_REPLAY_DOTTED_BEGIN",flush=True);replay.run()
    b.r.check_pins(pins)
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    dd.verify_permutations(props)
    L,pinch,J,derivation=inverse_rules()
    unknown={tuple(k) for item in data["checks"] for k in item["unknown"]}
    b.v.require(len(unknown)==9,"Inverse key scope")
    inverse={k:clean(dict(zip((BASE,MASTER),inverse_value(k,pinch,J)))) for k in sorted(unknown)}
    solution,constraints,reduced=solve_rows(data["checks"],U,inverse)
    expected={BASE:(d-3)*(3*d-10)*(3*d-8)/(64*(d-4)),MASTER:-(d-2)**3/(32*(d-4))}
    b.v.require(not clean({k:solution.get(k,0)-v for k,v in expected.items()}),"U candidate comparison")
    ddpath=dd.ROOT/"summary.json"
    b.v.require(pins.get(str(ddpath))==replay.SHA,"Double-dot pin")
    prior=b.v.load(ddpath)
    rules=[]
    for item in prior["results"]:
        key=tuple(item["integral"]);row=clean(dict(zip((BASE,MASTER,U),map(sp.sympify,item["coefficients"]))))
        final=substitute(row,{U:solution})
        b.v.require(set(final)<={BASE,MASTER},"Final rule support")
        rules.append({"integral":list(key),"coefficients": [str(final.get(k,0)) for k in (BASE,MASTER)],"remainder":m.shell.p.encode(final)})
    b.v.require(len(rules)==40 and len({tuple(x["integral"]) for x in rules})==40,"Rule scope")
    checks=[]
    mandatory=b.v.load(m.ROOT/"summary.json")
    b.v.require(len(mandatory["checks"])==15 and all(x["exact_pass"] is True for x in mandatory["checks"]),"Mandatory scope")
    for item in mandatory["checks"]:
        ij=tuple(item["operator"]);raw=m.shell.q.exact_row(BASE,kernel[ij],*ij)
        b.v.require(m.shell.p.encode(raw)==item["raw"],"Mandatory raw mismatch")
        checks.append({"seed":list(BASE),"operator":list(ij),"raw":item["raw"],"remainder":[],"exact_pass":True})
    for item,row in zip(data["checks"],reduced):
        seed=tuple(item["seed"]);ij=tuple(item["operator"])
        raw=m.shell.q.exact_row(seed,kernel[ij],*ij)
        b.v.require(m.shell.p.encode(raw)==item["raw"],"Dotted raw mismatch")
        final=substitute(row,{U:solution})
        b.v.require(not final,"Final exact replay")
        checks.append({"seed":list(seed),"operator":list(ij),"raw":item["raw"],"remainder":m.shell.p.encode(final),"exact_pass":True})
    b.v.require(len(checks)==195 and len({(tuple(x["seed"]),tuple(x["operator"])) for x in checks})==195,"Final row scope")
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_SECTOR204_INVERSE_RADIAL_REPLAY_NOT_CLOSURE","derivation":derivation,"L_minus1_over_A1_squared":str(L),"inverse_rules":[{"integral":list(k),"remainder":m.shell.p.encode(v)} for k,v in inverse.items()],"U_integral":list(U),"U_remainder":m.shell.p.encode(solution),"constraints":constraints,"constraint_rank":1,"results":rules,"checks":checks,"full_closure_proven":False,"evidence":pins}
    m.cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"inverse_rules":len(inverse),"constraints":len(constraints),"constraint_rank":1,"resolved_double_dots":len(rules),"exact_pass":len(checks),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
