"""Read-only exact residual symmetry and linear numerator audit."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_direct_joint as j
from examples import three_loop_stage5_vp05_202203_parent_affine as a
from examples import three_loop_stage5_vp05_202203_residual_projection as proj
b=j.b;p=j.p;sp=j.sp
ROOT=j.ROOT.parent/"vp05_stage5_202203_residual_symmetry"
SOURCE=j.ROOT/"report_1796941277528388600.json"
SHA="f21b0b288729439289e8a6ba3b131a6ef5bdb595e792917b5041ab6d1da03874"
PROJECTION=proj.ROOT/"report_1796940892683519400.json"
PROJECTION_SHA="714029a928972f2fa38aaabb41b1d7f45cb63319507946276ae9d77f65fe4db9"
def expand_rules(rules,masters,guard=lambda:None):
    # Protected masters are terminal even if a historical inventory has
    # an identity M -> M. Cyclic nonmaster components remain unknowns.
    rules={k:{h:sp.cancel(c) for h,c in row.items() if sp.cancel(c)!=0}
           for k,row in rules.items() if k not in masters}
    cycles=set()
    def detect(k,stack):
        guard()
        if k not in rules:return
        if k in stack:
            cycles.update(stack[stack.index(k):]);return
        if k in visited:return
        for h in rules[k]:detect(h,stack+(k,))
        visited.add(k)
    visited=set()
    for k in rules:detect(k,())
    memo={}
    def expand(k):
        guard()
        if k not in rules or k in cycles:return {k:sp.S.One}
        if k not in memo:
            out={}
            for h,c in rules[k].items():
                for z,v in expand(h).items():out[z]=out.get(z,0)+c*v
            memo[k]={z:sp.cancel(v) for z,v in out.items() if sp.cancel(v)!=0}
        return memo[k]
    return {k:expand(k) for k in rules},sorted(cycles)

def run():
    start=time.monotonic();deadline=start+540
    def guard():
        j.check_host()
        if time.monotonic()>deadline-20:raise TimeoutError("Symmetry budget")
    pins={str(SOURCE):SHA,str(PROJECTION):PROJECTION_SHA}
    b.r.check_pins(pins)
    src=b.v.load(SOURCE);pr=b.v.load(PROJECTION)
    for path,h in src["evidence"].items():
        b.v.require(path not in pins or pins[path]==h,"Pin collision")
        pins[path]=h
    b.r.check_pins(pins)
    b.v.require(src["stop"]=="direct_joint_complete" and src["auxiliary_stats_committed"] and len(src["direct_records"])==168 and src["direct_checks"]==src["global_checks"],"Direct receipt")
    residual={tuple(x["target"]) for x in src["residual_checks"]}
    b.v.require(len(residual)==22 and all(x["normal"]==[[[x["target"],1]],[[x["target"],1]]] for x in src["residual_checks"]),"Residual scope")
    boundary=b.v.load(j.s.lower.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    old=b.v.load(j.SOURCE)
    rules={tuple(k):j.s.lower.decode(v) for k,v in old["integrated_rules"]}
    b.v.require(len(masters)==63 and len(rules)==139 and len(src["rule_records"])==104,"Rule scope")
    for x in src["rule_records"]:
        k=tuple(x["target"]);b.v.require(k not in rules and k not in masters,"Rule overlap")
        rules[k]=j.s.lower.decode(x["rule"])
    protected_lhs=sorted(set(rules)&masters)
    expanded,cycles=expand_rules(rules,masters,guard)
    print("VP05_RESIDUAL_RULE_GRAPH",json.dumps({"protected_lhs":[list(k) for k in protected_lhs],"cycle_keys":[list(k) for k in cycles],"expanded":len(expanded),"candidate_only":sum(set(v)<=masters for v in expanded.values())}),flush=True)
    destinations=masters|set(expanded)|residual
    props=j.m.old.build_family_spec("VP05_full").propagators
    b.v.require(j.m.old.digest(j.m.old.build_kernel(props))==b.f.e.b.c.PIN,"Kernel")
    hits={tuple(k) for x in pr["verified"] for k in x["hits"]}&residual
    b.v.require(len(hits)==8,"Direct hits")
    sig={k:a.s.identity.signature(k,props) for k in destinations}
    prior={tuple(x["target"]):x for x in old["records"]}
    records=[];relations=[];budget=False
    for k in sorted(residual,key=lambda k:(k in hits,k)):
        rec={"target":list(k),"direct_hit":k in hits,"prior_screened":k in prior,"matches":[]}
        try:
            guard()
            for dst in sorted(destinations-{k}):
                guard()
                if sig[k]!=sig[dst]:continue
                # Prior search tested the old rule destinations and masters.
                # Only skip those pairs if the source was fully screened.
                if k in prior and not old["budget_stop"] and prior[k]["proof"] is None and dst in (masters|{tuple(z) for z,v in old["integrated_rules"]}):continue
                proof=a.s.identity.affine_match(k,dst,props,deadline-20)
                if proof:
                    row=expanded.get(dst,{dst:sp.S.One})
                    rec["matches"].append({"kind":"affine","certificate":proof,"rhs":p.encode(row),"candidate_only":set(row)<=masters})
            if sum(-v for v in k if v<0)==1:
                bases={tuple(max(v,0) for v in z) for z in destinations}
                for base in sorted(bases):
                    guard()
                    if sig[k]!=a.s.identity.signature(base,props):continue
                    for row,cert in a.linear_images(k,base,props,deadline-20):
                        guard();out={}
                        for h,c in row.items():
                            for z,v in expanded.get(h,{h:sp.S.One}).items():out[z]=out.get(z,0)+c*v
                        out={z:sp.cancel(v) for z,v in out.items() if sp.cancel(v)!=0}
                        if set(out)<=masters|residual and out!={k:sp.S.One}:
                            rec["matches"].append({"kind":"linear_numerator","certificate":cert,"base":list(base),"identity":p.encode(row),"rhs":p.encode(out),"candidate_only":set(out)<=masters})
            rec["complete"]=True
        except TimeoutError:
            rec["complete"]=False;budget=True
        records.append(rec)
        for x in rec["matches"]:relations.append({"target":list(k),**x})
        print("VP05_RESIDUAL_SYMMETRY",json.dumps({"target":list(k),"matches":len(rec["matches"]),"candidate_only":sum(x["candidate_only"] for x in rec["matches"]),"complete":rec["complete"]}),flush=True)
        if budget:break
    # Only report identities, no mutation or promotion.
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_RESIDUAL_SYMMETRY_NOT_RETENTION","records":records,"relations":relations,"protected_lhs":[list(k) for k in protected_lhs],"cycle_keys":[list(k) for k in cycles],"budget_stop":budget,"matrix_mutated":False,"promotion_ready":False,"full_closure_proven":False,"evidence":pins})
    print("VP05_RESIDUAL_SYMMETRY_REPORT",str(path),flush=True)
    print("VP05_STAGE5_RESIDUAL_SYMMETRY_NOT_RETENTION",json.dumps({"screened":sum(x["complete"] for x in records),"relations":len(relations),"candidate_only_targets":len({tuple(x["target"]) for x in relations if x["candidate_only"]}),"budget_stop":budget,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
