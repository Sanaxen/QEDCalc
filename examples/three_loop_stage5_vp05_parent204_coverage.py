"""Read-only coverage and original-IBP replay for actual sector204 scope."""
import json,time
from collections import Counter
from pathlib import Path
from examples import three_loop_stage5_vp05_parent204_dotted as dot
from examples import three_loop_stage5_vp05_parent204_shell as shell
from examples import three_loop_vp05_parent_exact_audit as audit
b=dot.b;sp=dot.sp;old=dot.r.old
ROOT=dot.ROOT.parent/"vp05_stage5_parent204_coverage"
DOT_SHA="e81a6d7299cbd65c532a1b7dbc128fb229347abd0fc833b6b4fc81e18507e159"
AUDIT_SHA="400d51ec311240d9c458f08922c988f5db790f544eca48ac5af9f55b233f054e"
MANIFEST_SHA="f64d1c98d73c221ce9d9ba990a9078388edf01caa8aa0d066d10fc2226e83a37"
def sector(k):return sum(1<<i for i,x in enumerate(k) if x>0)
def degree(k):return sum(-x for x in k if x<0),sum(max(x-1,0) for x in k)
def add_rule(rules,key,values):
    values={k:sp.cancel(v) for k,v in values.items() if v!=0}
    if key in rules and any(sp.cancel(rules[key].get(k,0)-values.get(k,0))!=0 for k in rules[key].keys()|values.keys()):
        raise ValueError("Conflicting exact rules "+str(key))
    rules[key]=values
def replay(row,rules):
    out={};missing=[]
    for key,c in row.items():
        if key not in rules:missing.append(key);continue
        for k,v in rules[key].items():out[k]=out.get(k,0)+c*v
    out={k:sp.cancel(v) for k,v in out.items()}
    return {k:v for k,v in out.items() if v!=0},sorted(missing)
def save_report(path,payload):
    # Keep the shared immutable-output check strict; normalize only this report.
    canonical=json.loads(json.dumps(payload,allow_nan=False))
    return b.s.common.save(path,canonical)

def run():
    start=time.monotonic()
    src=dot.ROOT/"summary.json";pins={str(src):DOT_SHA};b.r.check_pins(pins)
    data=b.v.load(src);pins.update(data["evidence"]);b.r.check_pins(pins)
    base=shell.BASE;master=b.f.a.CAND;masters=(base,master)
    b.v.require(data["masters"]==[list(k) for k in masters] and len(data["results"])==12,"Dot scope")
    prepath=b.c.AUDIT_DIR/shell.stop.s.l.REPORT
    pins[str(prepath)]=shell.stop.s.l.SHA
    pre=b.v.load(prepath)
    b.v.require(b.v.digest(b.c.DEFERRED_PATH)==pre["ledger_sha256"],"Ledger")
    pins[str(b.c.DEFERRED_PATH)]=pre["ledger_sha256"]
    manifest=b.c.AUDIT_DIR/"three_loop_vp05_full_masters_r8s3d0_candidate_r8s5d2_closure_manifest.json"
    pins[str(manifest)]=MANIFEST_SHA;b.r.check_pins(pins)
    m=b.v.load(manifest)
    candidates={b.gap.indices(x) for x in m["candidate_masters"]}
    mandatory={b.gap.indices(x) for x in m["closure_targets"]}
    b.v.require(len(candidates)==63 and None not in candidates and candidates==mandatory and all(k in candidates for k in masters),"Manifest scope")
    project=b.c.ROOT/"output"/"kira_vp05_full_masters_candidate_sector_closure_r8s3d0_r9s5d2_sec204"
    path=project/"mandatory_candidate_sector_closure_targets.txt"
    # Check all available historical sector204 mandatory files, not only the pilot.
    lists=[]
    for seed in ("r9s5d2","r8s6d2","r8s5d3"):
        path=b.c.ROOT/"output"/("kira_vp05_full_masters_candidate_sector_closure_r8s3d0_"+seed+"_sec204")/path.name
        if not path.is_file():
            lists.append({"seed":seed,"present":False});continue
        b.v.require(b.v.digest(path)=="81a104c9201457328a2912a7f0b12741b63bb7b5511f0ba6b4637f0b314ec64e","Mandatory SHA")
        pins[str(path)]="81a104c9201457328a2912a7f0b12741b63bb7b5511f0ba6b4637f0b314ec64e"
        keys={b.gap.indices(x) for x in shell.stop.cc._read_integrals(path,"VP05_full")}
        b.v.require(keys=={k for k in mandatory if sector(k)==204},"Actual mandatory mismatch")
        lists.append({"seed":seed,"present":True,"targets":[list(k) for k in sorted(keys)]})
    b.v.require(any(x["seed"]=="r8s6d2" and x["present"] for x in lists),"Missing actual s boundary")
    props=old.build_family_spec("VP05_full").propagators
    kernel=old.build_kernel(props)
    b.v.require(old.digest(kernel)==b.f.e.b.c.PIN,"Kernel")
    dot.verify_geometry(props)
    rules={k:{k:sp.S.One} for k in candidates}
    def ingest(rows):
        for item in rows:
            key=tuple(item["integral"]);vals=item["coefficients"]
            b.v.require(len(key)==12 and sector(key)==204 and len(vals)==2,"Analytic scope")
            add_rule(rules,key,dict(zip(masters,map(sp.sympify,vals))))
    ingest(data["results"])
    for root in (dot.r.ROOT,dot.s.ROOT):
        p=root/"summary.json";b.v.require(str(p) in pins,"Analytic pin")
        ingest(b.v.load(p)["results"])
    # Previously independently verified exact certificate scope.
    ap=audit.ROOT/"audit.json";pins[str(ap)]=AUDIT_SHA;b.r.check_pins(pins)
    ad=b.v.load(ap)
    b.v.require(len(ad["results"])==16 and all(x["exact_identity_verified"] for x in ad["results"]),"Prior audit")
    exact_targets=set()
    overlap=0
    for i,item in enumerate(ad["results"]):
        p=audit.PROOFS/f"target{i:02d}.json";pins[str(p)]=item["certificate_sha256"];b.r.check_pins({str(p):pins[str(p)]})
        cert=b.v.load(p);key=tuple(cert["target"])
        b.v.require(key==tuple(item["target"]),"Certificate target")
        vals={tuple(k):sp.sympify(v) for k,v in cert["remainder"]}
        b.v.require(set(vals)<=candidates,"Certificate support")
        overlap+=key in rules
        add_rule(rules,key,vals);exact_targets.add(key)
    # Scalar radial recurrence includes J0..J6.
    rows=dot.scalar.coefficients(6)
    for n,vals in enumerate(rows):
        key=list(base);key[4]=-n;add_rule(rules,tuple(key),dict(zip(masters,vals)))
    # Exact original rows at actual mandatory seed and all single-dot seeds.
    # No guessed zero for unknown lower sectors or unsupported numerators.
    checks=[];missing_counts=Counter()
    seeds=sorted({k for k in mandatory if sector(k)==204}|{tuple(x["integral"]) for x in data["results"]})
    for seed in seeds:
        for ij,entries in sorted(kernel.items()):
            raw=shell.q.exact_row(seed,entries,*ij)
            rem,missing=replay(raw,rules)
            if not missing and rem:raise ValueError("Original IBP mismatch "+str((seed,ij,rem)))
            missing_counts.update(missing)
            checks.append({"seed":list(seed),"operator":list(ij),"raw":shell.p.encode(raw),"missing":[list(k) for k in missing],"known_remainder":shell.p.encode(rem),"exact_pass":not missing and not rem})
    envelopes=[]
    for seed,rr,ss,dd in (("r9s5d2",9,5,2),("r8s6d2",8,6,2),("r8s5d3",8,5,3)):
        counts=Counter();known=Counter()
        for k in shell.boundary.envelope(204,rr,ss,dd):
            sd=degree(k);counts[sd]+=1;known[sd]+=k in rules
        envelopes.append({"seed":seed,"total":sum(counts.values()),"known":sum(known.values()),"groups":[{"s":s,"dots":d,"total":n,"known":known[s,d]} for (s,d),n in sorted(counts.items())]})
    b.r.check_pins(pins)
    ROOT.mkdir(exist_ok=True)
    result={"status":"VP05_SECTOR204_COVERAGE_NOT_CLOSURE","mandatory_lists":lists,"envelopes":envelopes,"prior_exact_targets":len(exact_targets),"overlap_exact_matches":overlap,"checks":checks,"missing_keys":[{"integral":list(k),"occurrences":v,"sector":sector(k),"degree":list(degree(k))} for k,v in missing_counts.most_common()],"evidence":pins,"full_closure_proven":False}
    dest=ROOT/"summary.json";save_report(dest,result)
    print(result["status"],json.dumps({"mandatory":lists,"envelopes":[{k:v for k,v in x.items() if k!="groups"} for x in envelopes],"rows":len(checks),"exact_pass":sum(x["exact_pass"] for x in checks),"missing_keys":len(missing_counts),"overlap":overlap,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
