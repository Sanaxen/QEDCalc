"""Consolidate completed diagnostics and explore 202/203 with pinned rules."""
import json,time,collections,itertools
from pathlib import Path
from examples import three_loop_stage5_vp05_sec228_massless as mass
from examples import three_loop_vp05_parent_inverse as inv
last=mass.last;res=mass.res;prev=mass.prev;front=mass.front;pilot=mass.pilot;lower=mass.lower;m=mass.m;b=mass.b;p=mass.p;sp=mass.sp;cov=mass.cov;retry=mass.retry;exact=mass.exact
ROOT=mass.ROOT.parent/"vp05_stage5_202203_frontier"
SOURCE=mass.ROOT/"report_1796802167577370800.json"
SHA="e6d72e564fba5e795f13170d5082bb75719e727a7bbe3ef286170cda96d1db0d"
def seed_shell(sec,smax,dmax):
    pos=tuple(i for i in range(12) if sec&(1<<i));neg=tuple(i for i in range(12) if i not in pos)
    for d in range(dmax+1):
        for dots in itertools.combinations_with_replacement(pos,d):
            for s in range(smax+1):
                for nums in itertools.combinations_with_replacement(neg,s):
                    k=[int(i in pos) for i in range(12)]
                    for i in dots:k[i]+=1
                    for i in nums:k[i]-=1
                    if p.q.scope(tuple(k),8,smax,dmax):yield tuple(k)
def run():
    start=time.monotonic();deadline=start+540
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    done=b.v.load(SOURCE);pins.update(done["evidence"]);b.r.check_pins(pins)
    b.v.require(done["status"]=="VP05_STAGE5_SEC228_MASSLESS_NOT_RETENTION" and done["result"]["exact_identity_verified"] is True,"Massless report")
    latest=b.v.load(mass.SOURCE);b.v.require(pins.get(str(mass.SOURCE))==mass.SHA,"Previous report pin")
    b.v.require(latest["status"]=="VP05_STAGE5_LOWER_RESIDUAL_EXACT_NOT_RETENTION" and sum(len(j["results"]) for j in latest["jobs"])==12 and [k for j in latest["jobs"] for k in j["unresolved"]]==[list(mass.TARGET)],"Last residual scope")
    for j in latest["jobs"]:
        b.v.require(not j["deferred"],"Deferred proof")
    b.v.require(pins.get(str(last.SOURCE))==last.SHA and pins.get(str(res.SOURCE))==res.SHA,"Inherited reports")
    b.v.require(pins.get(str(pilot.SOURCE))==pilot.SHA,"Rule pin")
    data=b.v.load(pilot.SOURCE)
    b.v.require(pins.get(str(lower.SOURCE))==lower.SHA,"Boundary pin")
    boundary=b.v.load(lower.SOURCE)
    candidates={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidates")
    rules={}
    for item in data["records"]:
        b.v.require(pins.get(item["source"])==item["source_sha256"],"Rule provenance")
        lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(len(rules)==75,"Rules")
    # Add the already certified pure/mixed/single-dot analytic rules and
    # inverse radial lower-sector rules, not newly guessed substitutions.
    dot=m.dot
    for root in (dot.ROOT,dot.r.ROOT,dot.s.ROOT):
        path=root/"summary.json"
        b.v.require(str(path) in pins,"Analytic pin")
        for item in b.v.load(path)["results"]:
            lower.add(rules,item["integral"],{j:v for j,v in zip((m.BASE,m.MASTER),map(sp.sympify,item["coefficients"])) if v!=0},candidates)
    for n,vals in enumerate(dot.scalar.coefficients(6)):
        k=list(m.BASE);k[4]=-n
        lower.add(rules,k,{j:v for j,v in zip((m.BASE,m.MASTER),vals) if v!=0},candidates)
    ip=lower.review.SOURCE
    b.v.require(pins.get(str(ip))==lower.review.SHA,"Inverse pin")
    for item in b.v.load(ip)["inverse_rules"]:
        lower.add(rules,item["integral"],lower.decode(item["remainder"]),candidates)
    # Normalize zero coefficients before comparison/substitution.
    rules={k:{j:sp.cancel(v) for j,v in row.items() if v!=0} for k,row in rules.items()}

    b.v.require(len(rules)==110,"Rule inventory")


    props=m.old.build_family_spec("VP05_full").propagators;kernel=m.old.build_kernel(props)
    b.v.require(m.old.digest(kernel)==b.f.e.b.c.PIN and len(kernel)==15,"Kernel")
    ROOT.mkdir(exist_ok=True)
    def reuse(report,root):
        count=0
        for j in report["jobs"]:
            for item in j["results"]:
                matches=[Path(k) for k,h in pins.items() if Path(k).parent==root and h==item["certificate_sha256"]]
                b.v.require(len(matches)==1 and item["exact_identity_verified"] is True,"Prior certificate pin")
                cert=b.v.load(matches[0])
                b.v.require(cert["target"]==item["target"] and cert["remainder"]==item["remainder"] and cert["sector"]==j["sector"],"Prior certificate scope")
                lower.add(rules,cert["target"],lower.decode(cert["remainder"]),candidates);count+=1
        return count
    b.v.require(reuse(b.v.load(res.SOURCE),prev.ROOT)==11 and len(rules)==121,"First certificate group")
    for item in b.v.load(last.SOURCE)["analytic_rules"]:
        lower.add(rules,item["target"],lower.decode(item["remainder"]),candidates)
    b.v.require(len(rules)==124,"Analytic group")
    b.v.require(reuse(latest,last.ROOT)==12 and len(rules)==134 and mass.TARGET not in rules,"Final rule group")

    item=done["result"];path=mass.ROOT/"target.json"
    b.v.require(pins.get(str(path))==item["certificate_sha256"],"Massless certificate pin")
    cert=b.v.load(path)
    b.v.require(cert["target"]==item["target"]==list(mass.TARGET) and cert["remainder"]==item["remainder"],"Massless certificate scope")
    lower.add(rules,cert["target"],lower.decode(cert["remainder"]),candidates)
    b.v.require(len(rules)==135,"Consolidated rules")
    pilot_report=pilot.ROOT/"summary.json"
    b.v.require(pins.get(str(pilot_report))==front.SHA,"Pilot summary pin")
    b.r.check_pins({str(pilot_report):front.SHA})
    prior=b.v.load(pilot_report)
    b.v.require(prior["status"]=="VP05_STAGE5_LOWER_BOUNDARY_PILOT_NOT_RETENTION" and sorted(j["sector"] for j in prior["jobs"])==[202,203,204,228],"Pilot summary scope")
    def original_pilot(sec):
        path=pilot.ROOT/f"sec{sec}.json";saved=b.v.load(path)
        b.v.require(saved["summary"]==next(j for j in prior["jobs"] if j["sector"]==sec) and saved["source_sha256"]==pilot.SHA,"Pilot scope")
        oldrules={tuple(x["target"]):lower.decode(x["remainder"]) for x in data["records"]}
        keys=set();raws=[]
        for rec in saved["records"]:
            k=tuple(rec["seed"]);ij=tuple(rec["operator"])
            b.v.require((k,ij) not in keys,"Duplicate pilot row");keys.add((k,ij))
            raw=p.q.exact_row(k,kernel[ij],*ij);sub,_=pilot.substitute(raw,oldrules)
            b.v.require(p.encode(raw)==rec["raw"] and p.encode(sub)==rec["substituted"],"Pilot original row replay")
            raws.append((k,ij,raw))
        mandatory={k for k in candidates if cov.sector(k)==sec}
        b.v.require(keys=={(k,ij) for k in pilot.schedule(sec,mandatory) for ij in kernel},"Pilot schedule")
        wanted=sorted({k for _,_,row in raws for k in row if cov.sector(k)==sec and k not in candidates and p.q.scope(k,8,6,2)},key=lambda k:(sum(abs(x) for x in k),k))[:32]
        b.v.require(len(wanted)==32 and all([x["target"] for x in c["substituted"]["targets"]]==[list(k) for k in wanted] for c in saved["checks"]),"Pilot target membership")
        pins[str(path)]=b.v.digest(path)
        return wanted,raws
    membership=[]
    for sec in (204,228):
        targets,_=original_pilot(sec)
        b.v.require(set(targets)<=set(rules),"Completed diagnostic membership")
        membership.append({"sector":sec,"targets":[list(k) for k in targets],"exact_rule_count":32})
    cov.save_report(ROOT/"rules.json",{"source_sha256":SHA,"candidates":[list(k) for k in sorted(candidates)],"rules":[[list(k),p.encode(v)] for k,v in sorted(rules.items())],"completed_diagnostics":membership,"full_closure_proven":False})
    print("VP05_202203_CONSOLIDATED",json.dumps({"rules":len(rules),"diagnostic_exact":64}),flush=True)
    # Historical A/B and lifted 203 certificates have already been converted
    # into the three physical-index recovery-gate rules in the 75-rule input.
    gate=lower.review.p.GATE_REPORT
    g=b.v.load(gate)
    b.v.require(str(gate) in pins and not g["review_issues"],"Physical SYSTEM gate")
    for k,row in g["candidate_rules"]:
        key=tuple(k);b.v.require(key in rules and rules[key]==lower.decode(row),"Historical basis exchange")
    # Regenerate original rows, not Kira weight IDs. Preserve unknowns.
    jobs=[]
    for sec in (202,203):
        wanted,raws=original_pilot(sec)
        mandatory={k for k in candidates if cov.sector(k)==sec}
        engines=[exact.Trace(pt[0],candidates,deadline) for pt in p.old.POINTS]
        seen=set();rows=[];sources=[]
        def insert(k,ij,raw):
            if (k,ij) in seen:return
            if time.monotonic()>=deadline:raise TimeoutError("202/203 deadline")
            seen.add((k,ij));sub,_=pilot.substitute(raw,rules);i=len(rows);rows.append(sub)
            sources.append({"index":i,"seed":list(k),"operator":list(ij)})
            for e,pt in zip(engines,p.old.POINTS):e.insert_source(p.field_row(sub,pt),i)
        for k,ij,raw in raws:insert(k,ij,raw)
        rounds=[]
        for rid in range(7):
            checks=[front.evaluate(e,wanted,rules,pt) for e,pt in zip(engines,p.old.POINTS)]
            count=last.residual_count(checks,candidates)
            stats={"sector":sec,"round":rid,"rows":len(rows),"ready":sum(all(x["candidate_only"] for x in t) for t in zip(*checks)),"residuals":len(count),"candidate_relations":[e.candidate_relations for e in engines]}
            path=ROOT/f"sec{sec}_round{rid:02d}.json"
            cov.save_report(path,{"source_sha256":SHA,"stats":stats,"sources":sources,"checks":checks,"residuals":[[list(k),n] for k,n in sorted(count.items())]})
            pins[str(path)]=b.v.digest(path);rounds.append({**stats,"sha256":pins[str(path)]})
            print("VP05_202203_ROUND",json.dumps(stats),flush=True)
            if not count or any(e.candidate_relations for e in engines) or rid==6:break
            seeded={k for k,ij in seen}
            if rid==0:
                selection=[k for k in seed_shell(sec,0,2) if k not in seeded]
            elif rid==1:
                selection=[k for k in seed_shell(sec,1,1) if k not in seeded]
            else:
                ranked=[]
                for k,ij in last.proposals(count,seeded,sec,kernel):
                    raw=p.q.exact_row(k,kernel[ij],*ij);sub,_=pilot.substitute(raw,rules)
                    normal=[inv.normal(p.field_row(sub,pt),e) for pt,e in zip(p.old.POINTS,engines)]
                    hits=[set(x)&set(count) for x in normal]
                    if not all(hits):continue
                    score=(sum(sum(count[k] for k in h) for h in hits),-sum(len(set(x)-set(count)-candidates) for x in normal))
                    ranked.append((tuple(-v for v in score),k,ij))
                selection=[]
                for _,k,ij in sorted(ranked):
                    if k not in selection:selection.append(k)
                    if len(selection)==24:break
            if not selection:break
            for k in selection:
                for ij,entries in sorted(kernel.items()):insert(k,ij,p.q.exact_row(k,entries,*ij))
        ready=[k for k,t in zip(wanted,zip(*checks)) if all(x["candidate_only"] for x in t)]
        # Reuse exact rules directly; new modular targets need DAG replay.
        direct=[list(k) for k in ready if k in rules]
        jobs.append({"sector":sec,"mandatory_candidates":[list(k) for k in sorted(mandatory)],"diagnostic_targets":[list(k) for k in wanted],"direct_exact":direct,"modular_ready":[list(k) for k in ready if k not in rules],"unresolved":[list(k) for k in wanted if k not in ready],"rounds":rounds,"final_checks":checks,"retention_proven":False})
    b.r.check_pins(pins)
    payload={"status":"VP05_STAGE5_202203_FRONTIER_NOT_RETENTION","rules":len(rules),"completed_diagnostics":membership,"jobs":jobs,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    path=ROOT/"summary.json";cov.save_report(path,payload)
    print(payload["status"],json.dumps({"direct_exact":sum(len(j["direct_exact"]) for j in jobs),"modular_ready":sum(len(j["modular_ready"]) for j in jobs),"unresolved":sum(len(j["unresolved"]) for j in jobs),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
