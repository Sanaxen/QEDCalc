"""Read-only inventory of remaining VP05 registration obligations.
Local analytic replay, full seed set retention and promotion are separate.
"""
import json,time
from collections import Counter
from pathlib import Path
from examples import three_loop_stage5_vp05_parent204_inverse_radial as inv
m=inv.m;b=m.b;cov=m.cov;stop=m.shell.stop
s=stop.s;l=s.l;p=l.p
ROOT=inv.ROOT.parent/"vp05_stage5_boundary_review"
SOURCE=inv.ROOT/"summary.json"
SHA="866b9cbc27d8baf35cd0ffb0a68a92240bf27dd6c4a9c37ec8c974e1f88c0d6a"
def classify(seed,local,analytic,full):
    if full:return "FULL_SEED_SET_MATCH"
    if local:return "HISTORICAL_LOCAL_EVIDENCE"
    if analytic:return "ANALYTIC_SAMPLE_REPLAY_NOT_RETENTION"
    return "LOCAL_EVIDENCE_GAP"
def run():
    start=time.monotonic()
    pins={str(SOURCE):SHA};b.r.check_pins(pins)
    report=b.v.load(SOURCE);pins.update(report["evidence"]);b.r.check_pins(pins)
    b.v.require(report["status"]=="VP05_SECTOR204_INVERSE_RADIAL_REPLAY_NOT_CLOSURE" and report["full_closure_proven"] is False,"Analytic status")
    b.v.require(len(report["checks"])==195 and all(x["exact_pass"] is True and not x["remainder"] for x in report["checks"]),"Exact replay scope")
    prepath=b.c.AUDIT_DIR/l.REPORT
    legacy_path=b.c.AUDIT_DIR/s.REPORT
    for path,sha in ((prepath,l.SHA),(legacy_path,s.SHA),(p.SOURCE,p.SHA)):
        b.v.require(pins.get(str(path),sha)==sha and b.v.digest(path)==sha,"Historical SHA "+str(path));pins[str(path)]=sha
    pre=b.v.load(prepath);legacy=b.v.load(legacy_path);history=b.v.load(p.SOURCE)
    counts=p.summarize(history["boundaries"])
    b.v.require(history["local_evidence_total"]==57 and b.v.digest(b.c.DEFERRED_PATH)==pre["ledger_sha256"],"History/ledger")
    candidates=pre["candidate_masters"]
    b.v.require(len(candidates)==len(set(candidates))==63,"Candidate scope")
    keys={b.gap.indices(x) for x in candidates}
    b.v.require(None not in keys and m.BASE in keys and m.MASTER in keys,"Candidate indices")
    rows={x["seed"]:x for x in legacy["rows"]}
    b.v.require(set(rows)==set(p.EXPECTED),"Boundary seed scope")
    output=b.c.ROOT/"output"
    # Recheck the actual standard mandatory target files and the stopped
    # trial receipt; never interpret partial masters as final evidence.
    for seed,row in rows.items():
        project=b.r.plain(Path(row["project"]),output)
        mandatory=project/l.cc.MANDATORY_NAME
        b.v.require(set(l.cc._read_integrals(mandatory,l.F))==set(candidates),"Standard mandatory scope "+seed)
        sha=b.v.digest(mandatory)
        b.v.require(pins.get(str(mandatory))==sha,"Mandatory pin "+seed)
    stopped=b.r.plain(output/"kira_vp05_full_stage5_s_trial_r8s6d2",output)
    receipt=stopped/"standard_guard_exit.json"
    b.v.require(b.v.digest(receipt)==stop.STOP_SHA and not (stopped/"standard_guard_running.lock").exists(),"S stop scope")
    stop.verify_stop(b.v.load(receipt))
    b.v.require(pins.get(str(receipt))==stop.STOP_SHA,"S receipt pin")
    dp=s.audit_d(output,pre,rows)
    for path,sha in dp.items():
        b.v.require(path not in pins or pins[path]==sha,"D pin conflict")
        pins[path]=sha
    b.r.check_pins(pins)
    # R historical set match is not a modern successful guard receipt.
    rr=rows["r9s5d2"]
    b.v.require(rr["status"]=="HISTORICAL_SET_MATCH_REVIEW" and rr["manifest_match"] and rr["master_count"]==63,"R historical scope")
    rp=Path(rr["master_source"])
    b.v.require(str(rp) in legacy["evidence"] and b.v.digest(rp)==legacy["evidence"][str(rp)],"R master pin")
    actual=l.cc._read_integrals(rp,l.F)
    b.v.require(len(actual)==63 and set(actual)==set(candidates),"R master membership")
    pins[str(rp)]=legacy["evidence"][str(rp)]
    cp=cov.ROOT/"summary.json"
    b.v.require(pins.get(str(cp))==m.SHA,"Coverage pin")
    coverage=b.v.load(cp)
    source={(tuple(x["seed"]),tuple(x["operator"])):x["raw"] for x in coverage["checks"]}
    got={(tuple(x["seed"]),tuple(x["operator"])):x["raw"] for x in report["checks"]}
    b.v.require(len(source)==len(got)==195 and source==got,"Original row membership")
    # Conservative envelope is not the actual mandatory target list.
    envelopes=[]
    for e in coverage["envelopes"]:
        seeds={tuple(x["seed"]) for x in report["checks"]}
        envelope=set(m.shell.boundary.envelope(204,*{"r9s5d2":(9,5,2),"r8s6d2":(8,6,2),"r8s5d3":(8,5,3)}[e["seed"]]))
        b.v.require(len(envelope)==e["total"],"Envelope count")
        envelopes.append({"seed":e["seed"],"conservative_envelope":len(envelope),"audited_seed_count":len(seeds&envelope),"not_a_closure_rate":True})
    obligations=[]
    for x in history["boundaries"]:
        seed=x["seed"];sec=x["sector"]
        local=x["local_evidence_present"]
        analytic=sec==204 and seed in ("r9s5d2","r8s6d2","r8s5d3")
        full=seed=="r8s5d3"
        targets=sorted(k for k in keys if cov.sector(k)==sec)
        b.v.require(len(targets)==x["candidate_count"],"Sector candidate count")
        obligations.append({"seed":seed,"sector":sec,"candidate_targets":[list(k) for k in targets],"historical_local_evidence":local,"analytic_sample_replay":analytic,"full_seed_set_match":full,"status":classify(seed,local,analytic,full),"historical_classification":x["classification"]})
    b.v.require(len(obligations)==78,"Obligation scope")
    remaining=[x for x in obligations if x["seed"]=="r8s6d2" and not x["historical_local_evidence"]]
    b.v.require(len(remaining)==14 and {x["sector"] for x in remaining}==stop.GAPS,"S gap scope")
    gates=[
        {"seed":"r9s5d2","status":"HISTORICAL_SET_MATCH_NO_MODERN_RECEIPT","standard_promotion_gate":False},
        {"seed":"r8s6d2","status":"STOPPED_FULL_SEED_LOCAL_GAPS","standard_promotion_gate":False},
        {"seed":"r8s5d3","status":"GUARDED_FULL_SEED_SET_MATCH_ISOLATED_PROJECT","standard_promotion_gate":False}]
    # D trial matches but is not the canonical standard project required by Stage4.
    b.r.check_pins(pins);ROOT.mkdir(exist_ok=True)
    payload={"status":"VP05_STAGE5_BOUNDARY_REVIEW_NOT_PROMOTION","candidate_count":63,"historical_local_total":57,"historical_counts":counts,"analytic_ibp_rows":195,"obligations":obligations,"s_remaining":remaining,"envelopes":envelopes,"gates":gates,"full_closure_proven":False,"promotion_ready":False,"evidence":pins}
    m.cov.save_report(ROOT/"summary.json",payload)
    print(payload["status"],json.dumps({"candidate_count":63,"historical_local_total":57,"analytic_ibp_rows":195,"full_seed_set_match_rows":26,"s_remaining_sectors":[x["sector"] for x in remaining],"gates":gates,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with b.c._controller_lock():
        b.c._cache_registry_once()
        b.v.require(set(b.c.execution_families())==set(b.c._load_deferred()["active"])=={"VP05_full"} and not b.c._promotion_ready_path("VP05_full").exists(),"Registry scope")
        run()
if __name__=="__main__":main()
