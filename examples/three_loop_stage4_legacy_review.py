"""Read-only historical evidence review; never promotes or rewrites old artifacts."""
from __future__ import annotations
import json
import time
from collections import Counter
from examples import three_loop_stage4_promotion_review as review
from examples import three_loop_master_basis_candidate_closure as cc
from examples import three_loop_master_basis_batch_controller as c
from examples.three_loop_master_basis_candidate_closure_reaudit import _completed_kira_log
from three_loop import master_basis_api as api

MASTERS = {"Q03_full","Q04_full","Q06_full","Q11_full","Q13_full","Q14_full",
           "Q15_full","Q16_full","Q19_full","Q24_full","VP01_full","VP02_full"}
FIREFLY = {"Q12_full","Q17_full","Q18_full","Q20_full","Q22_full"}
TARGETS = MASTERS | FIREFLY | {"VP03_full"}
MASTER_MODES = {"masters-initiate-union-plus-one-axis-closure",
                "masters-initiate-union-plus-iterative-one-axis-closure"}
FIRE_MODES = {"mandatory-union-plus-no-rerun-closure",
              "iterative-mandatory-union-plus-no-rerun-closure"}

def require(ok, message):
    review.require(ok, message)

def infer_scope(a, m, u, masters, union):
    refined = u.get("stage") == "master_basis_candidate_refinement"
    expected = "refined-candidate-only" if refined else "union-plus-candidate"
    targets = m["closure_targets"]
    require(len(targets) == len(set(targets)) == a["closure_target_count"]
            == m["closure_target_count"], "Closure count mismatch")
    # Historical full-union refinement predates closure_mode. Accept only
    # exact full-union equality, with no explicit conflicting mode.
    historical_full = (refined and "closure_mode" not in a and "closure_mode" not in m
                       and set(targets) == masters | union and set(targets) != masters)
    if historical_full:
        return "historical-refined-union-plus-candidate", targets
    for obj in (a, m):
        require("closure_mode" not in obj or obj["closure_mode"] == expected,
                "Conflicting closure mode")
    require(set(targets) == (masters if refined else masters | union),
            "Closure target scope mismatch")
    return expected, targets

def verify_closure(family, registered):
    output = (c.ROOT / "output").resolve()
    audit_root = c.AUDIT_DIR.resolve()
    ready = review.scoped(c._promotion_ready_path(family), audit_root)
    r = review.load(ready)
    baseline = api.build_family_spec(family).baseline_seed
    require(r.get("family") == family and r.get("baseline_seed") == baseline.tag
            and r.get("stage") == "master_basis_promotion_ready"
            and r.get("audit_pass") is True, "Ready identity mismatch")
    n = r["master_count"]
    require(type(n) is int and n > 0 and registered == r["proposed_master_basis_id"]
            == family.removesuffix("_full")+f"_final{n}", "Registered ID mismatch")
    mode = r["proof_mode"]
    solver = "masters" if family in MASTERS else "firefly"
    require(mode in (MASTER_MODES if solver == "masters" else FIRE_MODES),
            "Unexpected historical proof mode")
    source = review.scoped(r["master_basis_source"], output)
    masters = set(cc._read_integrals(source, family))
    require(len(masters) == n, "Candidate source count mismatch")
    proof = review.scoped(r["proof_audit"], audit_root)
    a = review.load(proof)
    require(a.get("family") == family and a.get("solver") == solver
            and a.get("baseline_seed") == baseline.tag
            and a.get("candidate_master_count") == n
            and a.get("audit_pass") is True
            and a.get("stable_under_one_axis_extensions") is True
            and not a.get("errors"), "Closure proof identity/status mismatch")
    envelope = cc._parse_seed(a["candidate_envelope"])
    stem = cc._stem(family, solver, baseline, envelope)
    require(proof == (audit_root / (stem + ("_audit.json" if solver == "masters"
                                            else "_reaudit.json"))).resolve(),
            "Unexpected proof path")
    manifest = review.scoped(audit_root / (stem + "_manifest.json"), audit_root)
    m = review.load(manifest)
    for key in ("family","solver","baseline_seed","candidate_envelope",
                "candidate_master_file","candidate_master_count","union_reduction_audit",
                "source_union_target_file","union_target_count","closure_target_count"):
        require(key in a and key in m and a[key] == m[key], "Manifest mismatch: "+key)
    require(review.scoped(a["candidate_master_file"], output) == source
            and set(m["candidate_masters"]) == masters, "Manifest candidate mismatch")
    up = review.scoped(a["union_reduction_audit"], audit_root)
    u = review.load(up)
    require(u.get("family") == family and u.get("solver") == solver
            and u.get("baseline_seed") == baseline.tag and u.get("audit_pass") is True
            and u.get("candidate_master_count") == n
            and u.get("required_envelope") == envelope.tag, "Union identity mismatch")
    require(set(u["candidate_masters"]) == masters and
            review.scoped(u["candidate_master_copy"], output) == source,
            "Union candidate mismatch")
    us = review.scoped(a["source_union_target_file"], output)
    require(review.scoped(u["source_target_file"], output) == us, "Union source mismatch")
    union = set(cc._read_integrals(us, family))
    require(len(union) == a["union_target_count"] == u["mandatory_target_count"],
            "Union count mismatch")
    scope, targets = infer_scope(a,m,u,masters,union)
    evidence = [ready,source,proof,manifest,up,us]
    if scope in ("refined-candidate-only", "historical-refined-union-plus-candidate"):
        parent = review.scoped(u["refined_from_closure_audit" if solver == "masters" else "refined_from_reaudit"], audit_root)
        p = review.load(parent)
        require(p.get("family") == family and p.get("baseline_seed") == baseline.tag,
                "Refinement parent mismatch")
        matches = [x for x in p["boundary_rows"]
                   if x["seed"] == u["refined_from_boundary_seed"]]
        require(len(matches) == 1 and matches[0]["master_count"] == n
                and p["candidate_master_count"] > n, "Refinement parent row mismatch")
        parent_row = matches[0]
        if solver == "masters":
            require(parent_row.get("refinement_candidate") is True
                    and not parent_row.get("new_masters"), "Parent subset not verified")
        else:
            require(parent_row.get("kira_completed") is True
                    and not parent_row.get("extra_masters")
                    and not parent_row.get("missing_mandatory_targets")
                    and not parent_row.get("extra_mandatory_targets"),
                    "Parent FireFly subset not verified")
        evidence.append(parent)
    rows = a["boundary_rows"]
    seeds = envelope.one_axis_extensions()
    require(len(rows) == 3 and {x["seed"] for x in rows} == {s.tag for s in seeds},
            "Boundary seeds mismatch")
    completion = []
    for seed in seeds:
        row = next(x for x in rows if x["seed"] == seed.tag)
        project = review.scoped(row["project"], output)
        require(project == cc._project(family,solver,baseline,seed).resolve(),
                "Boundary project mismatch")
        require(row.get("stable") is True and not row.get("error")
                and row.get("master_count") == n and not row.get("missing_candidate_masters")
                and not row.get("new_masters") and not row.get("extra_masters"),
                "Historical boundary row mismatch")
        mandatory = review.scoped(project / cc.MANDATORY_NAME, project)
        require(set(cc._read_integrals(mandatory,family)) == set(targets),
                "Actual mandatory scope mismatch")
        path, actual, _ = api.find_or_infer_masters(project,family,mandatory_targets=targets)
        path = review.scoped(path,project)
        require(path == review.scoped(row["masters_final"],project)
                and set(actual) == masters, "Actual boundary master mismatch")
        evidence.extend([mandatory,path])
        receipt = project / "standard_guard_exit.json"
        if receipt.exists():
            g = review.load(receipt)
            require(g.get("success") is True and g.get("reason") == "kira_exit"
                    and g.get("kira_returncode") == 0, "Guard receipt failed")
            evidence.append(receipt)
            completion.append("guard")
        else:
            log, ok, note = _completed_kira_log(project)
            if ok:
                evidence.append(review.scoped(log,project))
                completion.append("historical_log")
            elif solver == "masters" and log is None:
                completion.append("master_set_only")
            else:
                raise ValueError("FireFly completion not verified: "+note)
        if solver == "firefly":
            require(row.get("kira_completed") is True
                    and not row.get("missing_mandatory_targets")
                    and not row.get("extra_mandatory_targets"),
                    "Historical FireFly completion/scope mismatch")
    return {"status":"HISTORICAL_SET_MATCH_ONLY" if "master_set_only" in completion
            else "HISTORICAL_EVIDENCE_MATCH", "basis_id":registered,
            "proof_mode":mode,"closure_scope":scope,"completion":completion,
            "evidence":[{"path":str(p),"sha256":review.digest(p)}
                        for p in dict.fromkeys(evidence)]}

def vp03_details(family, registered):
    from examples import three_loop_master_basis_boundary_audit as ba
    output = c.ROOT / "output"
    ready = review.scoped(c._promotion_ready_path(family),c.AUDIT_DIR)
    r = review.load(ready)
    require(r.get("family")==family and r.get("proposed_master_basis_id")==registered
            and r.get("proof_mode")=="stable-one-axis-baseline"
            and r.get("audit_pass") is True,"VP03 ready identity mismatch")
    proof = review.scoped(r["proof_audit"],c.AUDIT_DIR)
    a = review.load(proof)
    baseline = api.build_family_spec(family).baseline_seed
    require(a.get("family")==family and a.get("baseline_seed")==baseline.tag
            and r.get("baseline_seed")==baseline.tag,"VP03 proof identity mismatch")
    source = review.scoped(r["master_basis_source"],output)
    masters = set(cc._read_integrals(source,family))
    require(len(masters)==r["master_count"]==a["baseline_master_count"]==17
            and source==review.scoped(a["baseline_master_source"],output),
            "VP03 baseline mismatch")
    rows = []
    evidence = [ready,proof,source]
    for seed in baseline.one_axis_extensions():
        path = review.scoped(ba._generic_master_copy(family,a["boundary_solver"],seed),output)
        actual = set(cc._read_integrals(path,family))
        evidence.append(path)
        rows.append({"seed":seed.tag,"count":len(actual),
                     "missing":sorted(masters-actual),"extra":sorted(actual-masters)})
    return {"status":"MATHEMATICAL_REVIEW_REQUIRED","basis_id":registered,"boundaries":rows,
            "evidence":[{"path":str(p),"sha256":review.digest(p)} for p in evidence]}

def main():
    with c._controller_lock():
        prior = review.load(c.AUDIT_DIR/"three_loop_stage4_promotion_review.json")
        targets = {r["family"]:r for r in prior["families"] if r["status"]=="REVIEW_REQUIRED"}
        require(set(targets)==TARGETS,"Unexpected original review scope")
        c._cache_registry_once()
        _, audit = api._global_registry()
        registry = audit["canonical_registry"]
        results = []
        for family, old in targets.items():
            registered = registry[family]["master_basis_id"]
            require(registered and registered==old["registered_basis_id"],
                    "Registered basis changed: "+family)
            row = {"family":family,"original_reason":old["reason"]}
            try:
                row.update(vp03_details(family,registered) if family=="VP03_full"
                           else verify_closure(family,registered))
            except Exception as exc:
                row.update(status="REVIEW_REQUIRED",reason=str(exc))
            results.append(row)
            print("STAGE4_LEGACY_FAMILY",json.dumps({k:v for k,v in row.items()
                  if k!="evidence"},ensure_ascii=False),flush=True)
        counts = dict(Counter(r["status"] for r in results))
        path = c.AUDIT_DIR / f"three_loop_stage4_legacy_review_{time.time_ns()}.json"
        with path.open("x",encoding="utf-8") as f:
            json.dump({"schema_version":1,"status":"HISTORICAL_REVIEW_NOT_PROMOTION",
                       "counts":counts,"families":results},f,indent=2,ensure_ascii=False)
        print("STAGE4_LEGACY_COUNTS",json.dumps(counts),flush=True)
        print("STAGE4_LEGACY_REPORT",path,flush=True)
        return 2 if any(r["status"]!="HISTORICAL_EVIDENCE_MATCH" for r in results) else 0

if __name__=="__main__":
    raise SystemExit(main())
