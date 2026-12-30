"""Read-only VP03 evidence inventory. No solver, promotion or proof claim."""
from __future__ import annotations
from collections import Counter
import gzip
import json
import re
import time
from pathlib import Path

FAMILY = "VP03_full"
BASIS = "VP03_final17"
PRIOR = "three_loop_stage4_legacy_review_1796423591107387000.json"
PRIOR_SHA = "e2543a4a90a102adf8fd4fc101a07911a8ba10e649794d895391f1f6629cdb03"
EXPECTED = {"r8s3d0": 17, "r7s4d0": 37, "r7s3d1": 17}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def describe(integral, n, top_sector):
    match = re.fullmatch(r"VP03_full\[(-?\d+(?:,-?\d+)*)\]", integral)
    require(match is not None, "Invalid VP03 integral: " + integral)
    a = tuple(map(int, match[1].split(",")))
    require(len(a) == n, "Wrong integral index count")
    sector = sum(1 << i for i, x in enumerate(a) if x > 0)
    return {"integral": integral, "sector": sector,
            "r": sum(max(x, 0) for x in a),
            "s": sum(max(-x, 0) for x in a),
            "d": sum(max(x - 1, 0) for x in a),
            "physical_subsector": sector & top_sector == sector}


def classify(base, named, n, top_sector):
    require(len(base) == 17 and set(named) == set(EXPECTED), "Unexpected baseline or seeds")
    rows = []
    for seed, count in EXPECTED.items():
        actual = named[seed]
        require(len(actual) == count and base <= actual, "Changed boundary: " + seed)
        rows.append({"seed": seed, "count": len(actual), "missing": [],
                     "extra": sorted(actual - base)})
    extra = [describe(x, n, top_sector) for x in sorted(named["r7s4d0"] - base)]
    groups = Counter((x["sector"], x["r"], x["s"], x["d"]) for x in extra)
    return rows, extra, [{"sector": k[0], "r": k[1], "s": k[2], "d": k[3], "count": v}
                         for k, v in sorted(groups.items())]


def log_status(path):
    fatal = ("Validation failed:", "terminate called", "Segmentation fault",
             "Traceback (most recent call last)")
    complete, errors = False, set()
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            complete |= "Total time:" in line
            errors.update(x for x in fatal if x in line)
    return {"total_time_marker": complete, "fatal_markers": sorted(errors),
            "completion_marker_only": complete and not errors}


def project_inventory(project, spec, seed, solver, expected, api, review):
    result = {"project": str(project), "raw_master_match": None, "files": {},
              "issues": [], "logs": []}
    def pin(path):
        p = review.scoped(path, project)
        result["files"][str(p)] = review.digest(p)
        return p
    if not project.is_dir():
        result["issues"].append("project_missing")
        return result
    try:
        raw_path, actual = api.find_master_list(project, FAMILY)
        pin(raw_path)
        result["raw_master_match"] = set(actual) == expected
        result["raw_master_count"] = len(actual)
        result["raw_only"] = sorted(set(actual) - expected)
        result["copy_only"] = sorted(expected - set(actual))
    except (ValueError, OSError) as exc:
        result["issues"].append("raw_master_unavailable: " + str(exc))
    for name in ("jobs.yaml", "config/integralfamilies.yaml", "config/kinematics.yaml",
                 "qedcalc_master_basis_manifest.json", "standard_guard_exit.json"):
        path = project / name
        if not path.is_file():
            result["issues"].append("missing: " + name)
            continue
        p = pin(path)
        if name == "jobs.yaml":
            result["jobs_yaml"] = p.read_text(encoding="utf-8")
            result["jobs_matches_current_recursive_render"] = (
                result["jobs_yaml"].strip() == api.render_jobs_yaml(spec, seed, solver=solver).strip())
        if name == "config/integralfamilies.yaml":
            result["family_config_matches_current_render"] = (
                p.read_text(encoding="utf-8").strip() == api.render_integralfamilies_yaml(spec).strip())
        if name == "config/kinematics.yaml":
            result["kinematics_matches_current_render"] = (
                p.read_text(encoding="utf-8").strip() == api.render_kinematics_yaml().strip())
        if name == "qedcalc_master_basis_manifest.json":
            result["manifest"] = review.load(p)
        if name == "standard_guard_exit.json":
            g = review.load(p)
            result["guard_success"] = (g.get("success") is True and g.get("reason") == "kira_exit"
                                       and g.get("kira_returncode") == 0)
    for path in sorted(set(project.glob("kira*.log")) | set(project.glob("kira*.log.gz"))):
        result["logs"].append({"path": str(pin(path)), **log_status(path)})
    return result


def main():
    from examples import three_loop_stage4_promotion_review as review
    from examples import three_loop_stage4_legacy_review as legacy
    from examples import three_loop_master_basis_boundary_audit as ba
    from examples import three_loop_master_basis_batch_controller as c
    from examples.three_loop_master_basis_pipeline import project_path
    from three_loop import master_basis_api as api
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    with c._controller_lock():
        c._cache_registry_once()
        _, audit = api._global_registry()
        registry = audit["canonical_registry"]
        schedule = build_master_basis_schedule(load_topologies())
        require(schedule["audit_pass"] and schedule["master_basis_complete_family_count"] == 45
                and schedule["complete_diagram_coverage"] == 72
                and schedule["open_mathematical_reviews"] == [FAMILY]
                and not c._load_deferred()["active"], "Registry or deferral changed")
        require(registry[FAMILY]["master_basis_id"] == BASIS
                and registry[FAMILY]["master_basis_mathematical_review"] == "OPEN_S_BOUNDARY_20_EXTRA"
                and registry["VP05_full"]["master_basis_id"] == "VP05_final63", "Basis changed")
        prior = review.scoped(c.AUDIT_DIR / PRIOR, c.AUDIT_DIR)
        require(review.digest(prior) == PRIOR_SHA, "Historical report pin mismatch")
        old = next(r for r in review.load(prior)["families"] if r["family"] == FAMILY)
        fresh = legacy.vp03_details(FAMILY, BASIS)
        for k in ("status", "basis_id", "boundaries", "evidence"):
            require(old[k] == fresh[k], "Historical VP03 mismatch: " + k)
        ready = review.load(c._promotion_ready_path(FAMILY))
        a = review.load(review.scoped(ready["proof_audit"], c.AUDIT_DIR))
        spec = api.build_family_spec(FAMILY)
        seed = spec.baseline_seed
        require(seed.tag == "r7s3d0", "Unexpected baseline")
        solver = a["boundary_solver"]
        source = review.scoped(ready["master_basis_source"], c.ROOT / "output")
        base = set(api.parse_masters_final(source, FAMILY))
        named = {s.tag: set(api.parse_masters_final(
            ba._generic_master_copy(FAMILY, solver, s), FAMILY)) for s in seed.one_axis_extensions()}
        rows, extra, groups = classify(base, named, len(spec.propagators), spec.top_sector)
        require(rows == fresh["boundaries"], "Boundary rows mismatch")
        named_all = {seed.tag: base, **named}
        union = set().union(*named_all.values())
        require(len(union) == 37, "Union size mismatch")
        aggregate = {x["seed"]: x for x in a["boundary_rows"]}
        require(set(aggregate) == set(EXPECTED), "Aggregate seed mismatch")
        for row in rows:
            x = aggregate[row["seed"]]
            require(x["master_count"] == row["count"] and x["missing_baseline"] == row["missing"]
                    and x["new_masters"] == row["extra"], "Aggregate master difference")
        union_evidence = None
        if a.get("union_target_file"):
            p = review.scoped(a["union_target_file"], c.ROOT / "output")
            union_evidence = {"path": str(p), "sha256": review.digest(p),
                              "matches_union": set(api.parse_masters_final(p, FAMILY)) == union}
        projects = []
        # Baseline source can come from a different solver: inspect the
        # actual boundary solver project without claiming its provenance.
        for s in (seed, *seed.one_axis_extensions()):
            p = project_path(FAMILY, s, solver).resolve()
            require(p.is_relative_to((c.ROOT / "output").resolve()), "Project escapes output")
            projects.append({"seed": s.tag, **project_inventory(
                p, spec, s, solver, named_all[s.tag], api, review)})
        later = c.AUDIT_DIR / "three_loop_stage4_legacy_review_1796424485474608600.json"
        later_evidence = None
        if later.is_file():
            later = review.scoped(later, c.AUDIT_DIR)
            row = next(r for r in review.load(later)["families"] if r["family"] == FAMILY)
            later_evidence = {"path": str(later), "sha256": review.digest(later),
                              "matches_historical": all(row.get(k) == fresh[k] for k in
                                                        ("status", "basis_id", "boundaries", "evidence"))}
        result = {"schema_version": 1, "status": "VP03_INVENTORY_NOT_REDUCTION_PROOF",
                  "family": FAMILY, "registered_basis": BASIS, "boundary_solver": solver,
                  "top_sector": spec.top_sector, "index_count": len(spec.propagators),
                  "historical_evidence": fresh["evidence"], "prior_sha256": PRIOR_SHA,
                  "later_review": later_evidence,
                  "baseline": sorted(base), "boundaries": rows, "extra_integrals": extra,
                  "extra_groups": groups, "union": sorted(union), "union_evidence": union_evidence,
                  "projects": projects,
                  "historical_stable": a["stable_under_one_axis_extensions"],
                  "historical_union_reduction_needed": a["union_reduction_needed"],
                  "historical_stability_rule": "baseline_subset_of_boundary",
                  "actual_reduction_proven": False, "global_independence_proven": False,
                  "registry_mutated": False, "solver_executed": False}
        path = c.AUDIT_DIR / f"three_loop_stage5_vp03_inventory_{time.time_ns()}.json"
        with path.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print("VP03_INVENTORY_COUNTS baseline=17 s_boundary=37 extra=20 union=37", flush=True)
        print("VP03_INVENTORY_GROUPS", json.dumps(groups), flush=True)
        print("VP03_INVENTORY_RAW", json.dumps([
            {"seed": p["seed"], "raw_match": p["raw_master_match"], "issues": p["issues"]}
            for p in projects]), flush=True)
        print("VP03_INVENTORY_REPORT", path, flush=True)
        print(result["status"], flush=True)


if __name__ == "__main__":
    main()
