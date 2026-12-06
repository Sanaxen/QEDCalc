"""LBL02 time-stop inventory; no solver or archive mutation."""
from __future__ import annotations
import json
import shutil
import time
from pathlib import Path
from argparse import Namespace
from examples import three_loop_stage4_promotion_review as v
from examples import three_loop_master_basis_batch_controller as c
from examples import three_loop_master_basis_candidate_closure as cc
from three_loop import master_basis_api as api

TARGETS={"LBL02_full":"r9s5d2"}
DEFERRED={"LBL02_full","VP05_full"}

def receipt_state(receipt, runtime_present):
    if receipt is None:
        return "UNKNOWN_RUNTIME" if runtime_present else "PREPARED_ONLY"
    if receipt.get("success") is True and receipt.get("reason")=="kira_exit" and receipt.get("kira_returncode")==0:
        return "COMPLETED"
    if receipt.get("success") is False and receipt.get("reason")=="time_stop" and receipt.get("kira_returncode") in (-15,-9):
        return "HISTORICAL_TIME_STOP"
    return "OTHER_STOP_REVIEW"

def inspect(family, failed_seed, entry):
    root=c.AUDIT_DIR.resolve()
    output=(c.ROOT/"output").resolve()
    baseline=api.build_family_spec(family).baseline_seed
    project=v.scoped(cc._project(family,"masters",baseline,cc._parse_seed(failed_seed)),output)
    reason=entry["reason"]
    v.require(reason.split("; local evidence:",1)[0]=="time_stop: "+str(project),
              "Deferral does not identify expected historical stop")
    v.require(not c._promotion_ready_path(family).exists(),"Unexpected promotion-ready artifact")
    matches=[]
    for p in root.glob(f"three_loop_{family.lower()}_masters_{baseline.tag}_candidate_*_closure_manifest.json"):
        p=v.scoped(p,root);m=v.load(p)
        if m.get("family")!=family or m.get("solver")!="masters" or m.get("baseline_seed")!=baseline.tag:continue
        if not any(x.get("seed")==failed_seed and Path(x["project"]).resolve()==project for x in m["boundaries"]):continue
        if cc._read_integrals(v.scoped(project/cc.MANDATORY_NAME,project),family)!=m["closure_targets"]:continue
        matches.append((p,m))
    v.require(len(matches)==1,"Missing/ambiguous stopped closure manifest")
    manifest,m=matches[0]
    envelope=cc._parse_seed(m["candidate_envelope"])
    v.require(manifest==cc._manifest_path(family,"masters",baseline,envelope).resolve(),"Manifest path mismatch")
    up=v.scoped(m["union_reduction_audit"],root);u=v.load(up)
    v.require(u.get("audit_pass") is True and u.get("family")==family and u.get("solver")=="masters"
              and u.get("baseline_seed")==baseline.tag and u.get("required_envelope")==envelope.tag,
              "Union identity mismatch")
    source=v.scoped(m["candidate_master_file"],output)
    union_source=v.scoped(m["source_union_target_file"],output)
    candidate=cc._read_integrals(source,family)
    union=cc._read_integrals(union_source,family)
    targets=m["closure_targets"]
    v.require(candidate==m["candidate_masters"]==u["candidate_masters"]
              and len(candidate)==m["candidate_master_count"]==u["candidate_master_count"]
              and source==v.scoped(u["candidate_master_copy"],output)
              and union_source==v.scoped(u["source_target_file"],output)
              and len(union)==m["union_target_count"]==u["mandatory_target_count"],"Candidate/union mismatch")
    refined=u.get("stage")=="master_basis_candidate_refinement"
    mode="refined-candidate-only" if refined else "union-plus-candidate"
    expected=list(dict.fromkeys(candidate if refined else union+candidate))
    v.require(m.get("closure_mode")==mode and targets==expected
              and len(targets)==m["closure_target_count"],"Closure target mismatch")
    # Check current resolver selects exactly the historical manifest scope.
    resolved=cc._resolve(Namespace(family=family,baseline_seed=baseline,solver="masters"))
    v.require(resolved[2].resolve()==up and resolved[3].tag==envelope.tag
              and resolved[8]==targets and resolved[9]==mode,"Current resolver differs")
    seeds=envelope.one_axis_extensions()
    v.require(len(m["boundaries"])==3 and {x["seed"] for x in m["boundaries"]}=={x.tag for x in seeds},
              "Boundary seed mismatch")
    evidence=[manifest,up,source,union_source]
    rows=[]
    for seed in seeds:
        p=v.scoped(cc._project(family,"masters",baseline,seed),output)
        row=next(x for x in m["boundaries"] if x["seed"]==seed.tag)
        v.require(Path(row["project"]).resolve()==p,"Boundary project mismatch")
        mandatory=v.scoped(p/cc.MANDATORY_NAME,p)
        v.require(cc._read_integrals(mandatory,family)==targets,"Actual mandatory list mismatch")
        evidence.extend([mandatory]+[v.scoped(p/f,p) for f in
                         ("jobs.yaml","config/integralfamilies.yaml","config/kinematics.yaml")])
        v.require(not (p/"standard_guard_running.lock").exists(),"Guard lock exists")
        receipt=p/"standard_guard_exit.json"
        g=None
        if receipt.exists():
            receipt=v.scoped(receipt,p);g=v.load(receipt);evidence.append(receipt)
        runtime=any((p/f).exists() for f in ("results","sectormappings","tmp",
                    "standard_guard_host_metrics.jsonl","standard_guard_host_stop",
                    "kira_masters_candidate_closure.log"))
        state=receipt_state(g,runtime)
        row={"seed":seed.tag,"project":str(p),"state":state,
             "receipt":g,"runtime_present":runtime}
        if state=="COMPLETED":
            path,actual,source_mode=api.find_or_infer_masters(p,family,mandatory_targets=targets)
            evidence.append(v.scoped(path,p))
            row.update(master_count=len(set(actual)),master_source_mode=source_mode,
                       missing_candidate=sorted(set(candidate)-set(actual)),
                       new_masters=sorted(set(actual)-set(candidate)))
        # Inspect only small runtime diagnostics, never use stopped masters.
        if state=="HISTORICAL_TIME_STOP":
            import re
            log=p/"kira_masters_candidate_closure.log"
            if log.exists():
                evidence.append(v.scoped(log,p))
                last_sector=None;last_phase=None;last_equations=None
                with log.open("r",encoding="utf-8",errors="replace") as f:
                    for line in f:
                        match=re.search(r"Generate equations for topology .*?, sector (\d+) \((\d+) of (\d+)\)",line)
                        if match:last_sector=list(map(int,match.groups()))
                        if any(x in line for x in ("Select equations recursively","solve forward","solve backward","Regenerate:","Number of selected equations","STANDARD_GUARD_RESULT")):last_phase=line.strip()[:1000]
                        if re.search(r"\d+ equations:",line):last_equations=line.strip()[:1000]
                row.update(last_sector=last_sector,last_phase=last_phase,last_equations=last_equations)
            for name in ("standard_guard_metrics.jsonl","standard_guard_host_metrics.jsonl"):
                metric=p/name
                if metric.is_file():
                    evidence.append(v.scoped(metric,p))
                    count=0;last=None
                    with metric.open("r",encoding="utf-8",errors="replace") as f:
                        for line in f:
                            try:last=json.loads(line);count+=1
                            except ValueError:pass
                    row[name]={"samples":count,"last":last}
        # Stopped and prepared-only master files are deliberately never read.
        rows.append(row)
    v.require(next(x for x in rows if x["seed"]==failed_seed)["state"]=="HISTORICAL_TIME_STOP",
              "Expected failed receipt not verified")
    safe=all(x["state"] in ("COMPLETED","HISTORICAL_TIME_STOP","PREPARED_ONLY") for x in rows)
    return {"family":family,"baseline":baseline.tag,"envelope":envelope.tag,
            "candidate_count":len(candidate),"target_count":len(targets),"boundaries":rows,
            "union_target_count":len(union),"closure_mode":mode,"candidate_masters":candidate,"closure_targets":targets,
            "target_sectors":cc._target_sectors(targets),"top_level_sectors":m.get("top_level_sectors"),
            "deferral":entry,"status":"RECOVERY_PLAN_REVIEW" if safe else "BLOCKED",
            "evidence":[{"path":str(p),"sha256":v.digest(p)} for p in dict.fromkeys(evidence)]}

def main():
    with c._controller_lock():
        ledger=c._load_deferred()
        v.require(set(ledger["active"])==DEFERRED,"Deferral scope changed")
        c._cache_registry_once()
        v.require(set(c.execution_families())==DEFERRED,"Pending registry scope changed")
        rows=[]
        for family,seed in TARGETS.items():
            try:
                row=inspect(family,seed,ledger["active"][family])
            except Exception as exc:
                row={"family":family,"status":"BLOCKED","reason":str(exc)}
            rows.append(row)
            print("LBL02_RECOVERY_PREFLIGHT",json.dumps({k:val for k,val in row.items()
                  if k!="evidence"},ensure_ascii=False),flush=True)
        free=shutil.disk_usage(c.ROOT/"output").free
        report=c.AUDIT_DIR/f"three_loop_stage5_lbl02_preflight_{time.time_ns()}.json"
        with report.open("x",encoding="utf-8") as f:
            json.dump({"schema_version":1,"status":"READ_ONLY_NOT_RELEASE",
                       "free_bytes":free,"ledger_sha256":v.digest(c.DEFERRED_PATH),
                       "families":rows},f,indent=2,ensure_ascii=False)
        print("LBL02_FREE_BYTES",free,flush=True)
        print("LBL02_RECOVERY_REPORT",report,flush=True)
        return 2 if free<50*10**9 or any(x["status"]=="BLOCKED" for x in rows) else 0

if __name__=="__main__":
    raise SystemExit(main())
