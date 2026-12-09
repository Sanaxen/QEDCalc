"""Bounded actual IBP row-space comparison, not a boundary retention proof."""
import json,time,functools
from examples import three_loop_stage5_vp05_lower_evidence as lower
from examples import three_loop_vp05_parent_substitution as p
m=lower.m;b=m.b;sp=m.sp;cov=m.cov
ROOT=lower.ROOT.parent/"vp05_stage5_lower_boundary_pilot"
SOURCE=lower.ROOT/"summary.json"
SHA="c22ae3fa7e70b223e9764f9fb565dc7adf1c842490e79f473eb0d92827c07a21"
SECTORS=(204,202,228,203)
# Candidate seeds plus high-numerator shell samples; no exhaustive envelope.
def schedule(sec,targets):
    pos=[i for i in range(12) if sec&(1<<i)]
    neg=[i for i in range(12) if not sec&(1<<i)]
    base=tuple(int(i in pos) for i in range(12))
    seeds=set(targets)|{base}
    for i in neg:
        for n in (5,6):
            ex=list(base);ex[i]=-n;seeds.add(tuple(ex))
    for i in pos:
        ex=list(base);ex[i]+=1;seeds.add(tuple(ex))
    return sorted(seeds)
def substitute(row,rules):
    out={};used=set()
    for k,c in row.items():
        if k in rules:used.add(k)
        for j,v in rules.get(k,{k:sp.S.One}).items():
            out[j]=out.get(j,0)+c*v
    return {k:sp.cancel(v) for k,v in out.items() if sp.cancel(v)!=0},used
def stats(rows,candidates):
    keys={k for row in rows for k in row}
    return {"columns":len(keys),"noncandidate_columns":len(keys-candidates),"terms":sum(map(len,rows))}
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    b.v.require(data["status"]=="VP05_STAGE5_LOWER_EVIDENCE_NOT_RETENTION" and len(data["records"])==75,"Lower evidence")
    bp=lower.SOURCE
    b.v.require(pins.get(str(bp))==lower.SHA,"Boundary pin")
    boundary=b.v.load(bp)
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidate set")
    rules={}
    for item in data["records"]:
        b.v.require(pins.get(item["source"])==item["source_sha256"],"Rule source pin")
        lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(len(rules)==75,"Rule count")
    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN and len(kernel)==15,"Kernel")
    ROOT.mkdir(exist_ok=True)
    jobs=[]
    for sec in SECTORS:
        targets={tuple(k) for x in data["sectors"] if x["sector"]==sec for k in x["mandatory_targets"]}
        b.v.require(targets=={k for k in candidates if cov.sector(k)==sec},"Mandatory targets")
        seeds=schedule(sec,targets)
        b.v.require(all(p.q.scope(k,8,6,2) for k in seeds),"Seed scope")
        raw=[];after=[];records=[];used=set()
        for k in seeds:
            if time.monotonic()>=deadline:raise TimeoutError("Pilot deadline")
            p.f.e.b.a.memory()
            for ij,entries in sorted(kernel.items()):
                row=p.q.exact_row(k,entries,*ij)
                sub,u=substitute(row,rules);used.update(u)
                raw.append(row);after.append(sub)
                records.append({"seed":list(k),"operator":list(ij),"raw":p.encode(row),"substituted":p.encode(sub)})
        # Compare same noncandidate targets, not protected candidates themselves.
        wanted=sorted({k for row in raw for k in row if cov.sector(k)==sec and k not in candidates and p.q.scope(k,8,6,2)},key=lambda k:(sum(abs(x) for x in k),k))[:32]
        b.v.require(bool(wanted),"Nonvacuous diagnostic targets")
        checks=[]
        for point in p.old.POINTS:
            # Add explicit known-rule rows to both systems for a fair comparison.
            # Raw-only is additionally retained to quantify benefit of prior rules.
            base=p.modular(raw,wanted,candidates,point,deadline)
            augmented=list(raw)
            for k in sorted(used):
                rr={k:sp.S.One}
                for j,v in rules[k].items():rr[j]=rr.get(j,0)-v
                augmented.append(rr)
            aug=p.modular(augmented,wanted,candidates,point,deadline)
            eng=p.Echelon(point[0],candidates,deadline)
            for row in after:eng.insert(p.field_row(row,point))
            # Reconstruct each original target using its known rule if available.
            final=[]
            for k in wanted:
                free={}
                for j,v in p.field_row(rules.get(k,{k:sp.S.One}),point).items():
                    for ex,c in eng.target(j)["remainder"]:
                        ex=tuple(ex);free[ex]=(free.get(ex,0)+v*c)%point[0]
                free={k:v for k,v in free.items() if v}
                final.append({"target":list(k),"candidate_only":set(free)<=candidates,"remainder":[[list(k),v] for k,v in sorted(free.items())]})
            checks.append({"point":list(point),"raw":base,"augmented":aug,"substituted":{"pivot_rank":len(eng.piv),"candidate_only_relations":eng.candidate_relations,"targets":final,"candidate_only_targets":sum(x["candidate_only"] for x in final)}})
        summary={"sector":sec,"seeds":len(seeds),"rows":len(raw),"raw":stats(raw,candidates),"substituted":stats(after,candidates),"rules_used":len(used),"diagnostic_targets":len(wanted),"candidate_only_raw":[x["raw"]["candidate_only_targets"] for x in checks],"candidate_only_augmented":[x["augmented"]["candidate_only_targets"] for x in checks],"candidate_only_substituted":[x["substituted"]["candidate_only_targets"] for x in checks],"candidate_relation_counts":[x["substituted"]["candidate_only_relations"] for x in checks],"retention_proven":False}
        payload={"summary":summary,"records":records,"checks":checks,"rules_used":[list(k) for k in sorted(used)],"source_sha256":SHA,"full_closure_proven":False}
        cov.save_report(ROOT/f"sec{sec}.json",payload)
        jobs.append(summary);print("VP05_LOWER_BOUNDARY_PILOT",json.dumps(summary),flush=True)
    b.r.check_pins(pins)
    payload={"status":"VP05_STAGE5_LOWER_BOUNDARY_PILOT_NOT_RETENTION","jobs":jobs,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"jobs":len(jobs),"rows":sum(x["rows"] for x in jobs),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
