"""Independent certificate audit and read-only sampled dependency substitution."""
import collections,json,time
from examples import three_loop_stage5_vp05_202203_lower_exact_all as a
j=a.j;f=a.f;l=a.l;sp=a.sp
ROOT=a.ROOT.parent/"vp05_stage5_202203_lower_integration"
CERT=a.ROOT/"report_1796938824886053700.json"
SHA="f55ce176dfcede0befe58fe69640e7fc5e5c7ae6f3fdb1d5b06b161206e16117"
def apply(row,rules,prime):
    out={}
    for k,c in row.items():
        for h,v in rules.get(k,{k:1}).items():
            z=(out.get(h,0)+c*v)%prime
            if z:out[h]=z
            else:out.pop(h,None)
    return out
def metrics(before,after,protected,rules):
    b=set(before)-protected;t=set(after)-protected
    return {"before":len(b),"after":len(t),"applied":len(b&rules),"removed":[list(k) for k in sorted(b-t)],"introduced":[list(k) for k in sorted(t-b)],"sectors":dict(collections.Counter(f.sector(k) for k in t))}
def run():
    start=time.monotonic()
    def guard():
        if time.monotonic()-start>=240:raise TimeoutError("integration budget")
        j.check_host()
    def clean(x):
        guard();v=sp.cancel(x)
        if len(str(v))>16000:raise j.Cap("coefficient")
        return v
    j.b.r.check_pins({str(CERT):SHA})
    cert=j.b.v.load(CERT)
    j.b.v.require(cert["status"]=="VP05_STAGE5_LOWER_EXACT_ALL_NOT_RETENTION" and cert["stop"]=="completed" and cert["proved"]==53 and not cert["failed"],"Certificate scope")
    pins=dict(cert["evidence"]);pins[str(CERT)]=SHA
    j.b.r.check_pins(pins)
    for p,h in [(l.SOURCE,l.SHA),(f.SOURCE,f.SHA),(j.SOURCE,j.SHA),(j.s.lower.SOURCE,j.s.lower.SHA),*a.REPORTS,(a.PURE,a.PURE_SHA)]:
        j.b.v.require(pins.get(str(p))==h,"Evidence chain")
    src=j.b.v.load(l.SOURCE);adaptive=j.b.v.load(f.SOURCE)
    boundary=j.b.v.load(j.s.lower.SOURCE);report=j.b.v.load(j.SOURCE)
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    old={tuple(k):j.s.lower.decode(v) for k,v in report["integrated_rules"]}
    j.b.v.require(len(masters)==63 and len(old)==139 and all(set(v)<=masters for v in old.values()),"Existing rules")
    kernel=j.m.old.build_kernel(j.m.old.build_family_spec("VP05_full").propagators)
    j.b.v.require(j.m.old.digest(kernel)==j.b.f.e.b.c.PIN,"Kernel")
    reports=[j.b.v.load(p) for p,h in a.REPORTS]
    rules={};audit=[];cache={}
    for item in cert["results"]:
        guard();sec=item["sector"];k=tuple(item["target"])
        j.b.v.require(sec in (139,195,201) and f.sector(k)==sec and k not in rules and k not in masters and k not in old,"Target scope")
        lane=next(x for x in src["lanes"] if x["sector"]==sec)
        targets={tuple(x["key"]) for x in lane["targets"]}
        allowed={(tuple(x["seed"]),tuple(x["operator"])):x for x in lane["local_ibp"]["verified"]}
        normal={tuple(h):clean(sp.sympify(v)) for h,v in item["normal"]}
        j.b.v.require(k in targets and len(normal)==len(item["normal"]) and all(v and l.order(h,sec,targets,masters)<l.order(k,sec,targets,masters) for h,v in normal.items()),"Descending rule")
        combined={};seen=set()
        for ref in item["source_coefficients"]:
            seed=tuple(ref["seed"]);ij=tuple(ref["operator"]);r=(seed,ij)
            j.b.v.require(r in allowed and r not in seen and ij in kernel,"Source scope")
            seen.add(r)
            if r not in cache:
                raw=j.p.q.exact_row(seed,kernel[ij],*ij)
                j.b.v.require(j.p.encode(raw)==allowed[r]["raw"] and all(f.sector(h)&sec==f.sector(h) for h in raw),"Raw replay")
                cache[r]=raw
            a.add(combined,cache[r],clean(sp.sympify(ref["coefficient"])),clean)
        corrections=set()
        for h,v in item["rule_corrections"]:
            h=tuple(h);j.b.v.require(h in old and h not in corrections,"Correction scope")
            corrections.add(h);identity={h:sp.S.One};a.add(identity,old[h],-1,clean)
            a.add(combined,identity,clean(sp.sympify(v)),clean)
        expected={k:sp.S.One};a.add(expected,normal,-1,clean)
        j.b.v.require(bool(seen) and combined==expected,"Independent certificate replay")
        prev=next(x for x in reports[0 if sec==139 else 1]["results"] if x["sector"]==sec)
        check=next(x for x in prev["stages"][-1]["checks"] if tuple(x["target"])==k)
        j.b.v.require(all(a.enc(j.p.field_row(normal,pt))==n for pt,n in zip(j.p.old.POINTS,check["normal"])),"Sample replay")
        rules[k]=normal;audit.append({"target":list(k),"sources":len(seen),"corrections":len(corrections),"exact_replay":True})
    j.b.v.require(len(rules)==53 and dict(collections.Counter(f.sector(k) for k in rules))=={139:3,195:8,201:42} and all(not set(v)&set(rules) for v in rules.values()),"Rule inventory")
    print("VP05_LOWER_INTEGRATION_AUDIT",json.dumps({"proved":len(audit),"unique_sources":len(cache),"with_corrections":sum(bool(x["corrections"]) for x in audit)}),flush=True)
    residuals={tuple(k) for k,v in adaptive["remaining"]}
    j.b.v.require(adaptive["status"]=="VP05_STAGE5_ADAPTIVE_JOINT_NOT_RETENTION" and adaptive["stop"]=="adaptive_candidates_exhausted" and adaptive["paired_prefix"]==8580 and len(residuals)==22,"Adaptive scope")
    focus=list(adaptive["focus_record"].values())
    j.b.v.require(len(focus)==2 and all(x["free_counts"]==[1567,1567] and x["same_support"] for x in focus),"Focus scope")
    protected=masters|residuals
    output=[]
    for x in focus:
        pair=[];summaries=[]
        for pt,encoded in zip(j.p.old.POINTS,x["normal"]):
            guard();before={tuple(k):v for k,v in encoded}
            j.b.v.require(len(before)==len(encoded) and len(set(before)-protected)==1567 and set(rules)<=set(before)-protected,"Focus support")
            field={k:j.p.field_row(v,pt) for k,v in rules.items()}
            after=apply(before,field,pt[0])
            j.b.v.require(not set(after)&set(rules),"Substitution completeness")
            m=metrics(before,after,protected,set(rules));summaries.append(m);pair.append(after)
        record={"target":x["target"],"metrics":summaries,"normal":[a.enc(n) for n in pair],"same_support":set(pair[0])==set(pair[1]),"common_free":len((set(pair[0])&set(pair[1]))-protected)}
        output.append(record)
        print("VP05_LOWER_INTEGRATION_FOCUS",json.dumps({"target":x["target"],"before":[m["before"] for m in summaries],"after":[m["after"] for m in summaries],"removed":[len(m["removed"]) for m in summaries],"introduced":[len(m["introduced"]) for m in summaries],"same_support":record["same_support"]}),flush=True)
    j.b.r.check_pins(pins);guard()
    ROOT.mkdir(exist_ok=True);path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_LOWER_INTEGRATION_NOT_RETENTION","audit":audit,"rules":[[list(k),j.p.encode(v)] for k,v in sorted(rules.items())],"focus":output,"residual_count_before":22,"residual_count_after":None,"residual_rank_recomputed":False,"matrix_mutated":False,"evidence":pins,"full_closure_proven":False,"promotion_ready":False})
    print("VP05_LOWER_INTEGRATION_REPORT",str(path),flush=True)
    print("VP05_STAGE5_LOWER_INTEGRATION_NOT_RETENTION",json.dumps({"audited":53,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with j.b.c._controller_lock():
        j.b.c._cache_registry_once()
        j.b.v.require(set(j.b.c.execution_families())==set(j.b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
