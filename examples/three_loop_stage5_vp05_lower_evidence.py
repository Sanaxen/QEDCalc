"""Inventory pinned historical exact reductions for four lower S-gap sectors.
This is reuse scope verification, not a new independent certificate replay.
"""
import json,time
from pathlib import Path
from examples import three_loop_stage5_vp05_boundary_review as review
m=review.m;b=m.b;sp=m.sp;cov=m.cov
ROOT=review.ROOT.parent/"vp05_stage5_lower_evidence"
SOURCE=review.ROOT/"summary.json"
SHA="cfaec0abb88476392f81d38ca4a7586673784672882e5a4cdb6af6a5dfbf55f9"
SECTORS=(202,203,204,228)
def decode(items):
    out={}
    for k,v in items:
        k=tuple(k)
        if len(k)!=12 or any(type(x)!=int for x in k) or k in out:raise ValueError("Integral key")
        value=sp.cancel(sp.sympify(v))
        if value.free_symbols-{m.d,m.z}:raise ValueError("Coefficient variables")
        if value:out[k]=value
    return out
def add(rules,key,row,candidates):
    key=tuple(key)
    if not set(row)<=candidates:raise ValueError("Outside candidate support")
    if key in candidates and row!={key:sp.S.One}:raise ValueError("Candidate relation requires review")
    if key in rules and any(sp.cancel(rules[key].get(k,0)-row.get(k,0))!=0 for k in set(rules[key])|set(row)):
        raise ValueError("Conflicting exact reductions")
    rules[key]=row
def run():
    start=time.monotonic();pins={str(SOURCE):SHA};b.r.check_pins(pins)
    data=b.v.load(SOURCE);pins.update(data["evidence"]);b.r.check_pins(pins)
    b.v.require(data["status"]=="VP05_STAGE5_BOUNDARY_REVIEW_NOT_PROMOTION" and data["promotion_ready"] is False,"Boundary scope")
    candidates={tuple(k) for x in data["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    b.v.require(len(candidates)==63,"Candidate set")
    def load(path):
        path=Path(path)
        b.v.require(str(path) in pins and b.v.digest(path)==pins[str(path)],"Unpinned evidence "+str(path))
        return b.v.load(path)
    def locate(folder,name):
        paths=[Path(k) for k in pins if Path(k).parent.name==folder and Path(k).name==name]
        b.v.require(len(paths)==1,"Evidence location "+folder+"/"+name)
        return paths[0]
    rules={};records=[]
    def put(key,row,path,kind):
        key=tuple(key);sec=cov.sector(key)
        if sec not in SECTORS:return
        add(rules,key,row,candidates)
        records.append({"sector":sec,"target":list(key),"remainder":m.shell.p.encode(row),"source":str(path),"source_sha256":pins[str(path)],"kind":kind,"candidate_target":key in candidates})
    # Historical physical-index replay and explicit basis exchange.
    gate=review.p.GATE_REPORT;g=load(gate)
    b.v.require(g["status"]=="VP05_RECOVERY_GATE_REVIEW_REQUIRED" and not g["review_issues"],"Recovery gate")
    for key,row in g["candidate_rules"]:put(key,decode(row),gate,"physical_SYSTEM_basis_exchange")
    # Independently audited 204 certificates, match by audited hash.
    ap=locate("vp05_parent_exact_audit12","audit.json");audit=load(ap)
    b.v.require(len(audit["results"])==16 and all(x["exact_identity_verified"] for x in audit["results"]),"204 audit scope")
    for item in audit["results"]:
        paths=[Path(k) for k,h in pins.items() if h==item["certificate_sha256"] and Path(k).parent.name=="vp05_parent_exact11"]
        b.v.require(len(paths)==1,"204 certificate hash")
        path=paths[0];cert=load(path)
        b.v.require(cert["target"]==item["target"],"204 target identity")
        put(cert["target"],decode(cert["remainder"]),path,"audited_exact_DAG")
    # Consolidated final diagnostic report includes four older and twelve
    # newer 228 certificates; do not confuse diagnostics with seed retention.
    paths=[Path(k) for k in pins if Path(k).parent.name=="vp05_final_diagnostic_exact20" and Path(k).name.startswith("report_")]
    b.v.require(len(paths)==1,"Final diagnostic report")
    final=load(paths[0]);b.v.require(final["diagnostic_verified"]==64 and final["full_closure_proven"] is False,"Diagnostic scope")
    for item in final["prior_proofs"]:
        if item["sector"]!=228:continue
        path=Path(item["path"]);cert=load(path)
        b.v.require(pins[str(path)]==item["sha256"] and cert["target"]==item["target"],"228 prior certificate")
        put(cert["target"],decode(cert["remainder"]),path,"audited_exact_DAG")
    for job in final["jobs"]:
        if job["sector"]!=228:continue
        b.v.require(not job["unresolved"],"228 unresolved diagnostics")
        for item in job["results"]:
            paths=[Path(k) for k,h in pins.items() if h==item["certificate_sha256"] and Path(k).parent.name=="vp05_final_diagnostic_exact20"]
            b.v.require(len(paths)==1 and item["exact_identity_verified"],"228 final certificate")
            path=paths[0];cert=load(path)
            b.v.require(cert["target"]==item["target"] and cert["remainder"]==item["remainder"],"228 target identity")
            put(cert["target"],decode(cert["remainder"]),path,"audited_exact_DAG")
    ip=review.SOURCE;ir=load(ip)
    b.v.require(len(ir["checks"])==195 and all(x["exact_pass"] and not x["remainder"] for x in ir["checks"]),"204 replay")
    for item in ir["results"]+ir["inverse_rules"]:
        put(item["integral"],decode(item["remainder"]),ip,"analytic_exact_replay")
    rows=[]
    for sec in SECTORS:
        targets={tuple(k) for x in data["s_remaining"] if x["sector"]==sec for k in x["candidate_targets"]}
        b.v.require(targets=={k for k in candidates if cov.sector(k)==sec},"Mandatory membership")
        known={k for k in rules if cov.sector(k)==sec}
        envelope=set(m.shell.boundary.envelope(sec,8,6,2))
        row={"sector":sec,"mandatory_targets":[list(k) for k in sorted(targets)],"mandatory_count":len(targets),"unique_reduction_keys":len(known),"noncandidate_reduction_keys":len(known-candidates),"known_keys_in_conservative_envelope":len(known&envelope),"conservative_envelope_count":len(envelope),"retention_proven":False,"next":"restricted_boundary_retention_review"}
        rows.append(row);print("VP05_LOWER_EVIDENCE",json.dumps(row),flush=True)
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_LOWER_EVIDENCE_NOT_RETENTION","sectors":rows,"records":records,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"sectors":len(rows),"mandatory_count":sum(x["mandatory_count"] for x in rows),"unique_rules":len(rules),"records":len(records),"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
