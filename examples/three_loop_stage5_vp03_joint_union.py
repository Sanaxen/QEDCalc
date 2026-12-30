"""Guarded joint S/D union identification for VP03. Never promotes a basis."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from examples.three_loop_stage5_vp03_inventory import (
    PRIOR, PRIOR_SHA, classify, describe, log_status, require)

F = "VP03_full"
NAME = "three_loop_stage5_vp03_inventory_1798602087335408600.json"
SHA = "3eb304342ac6014d1e18e120c68427f81dd2562224a2b914e5253487c105dba7"
LOG = "vp03_joint_union.log"
INPUTS = ("jobs.yaml", "config/integralfamilies.yaml", "config/kinematics.yaml",
          "mandatory.txt", "preferred.txt", "qedcalc_master_basis_manifest.json")
RECEIPT = "vp03_joint_input_receipt.json"
STATUS = "VP03_JOINT_UNION_IDENTIFICATION_NOT_REDUCTION_PROOF"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_inventory(d):
    require(d["status"] == "VP03_INVENTORY_NOT_REDUCTION_PROOF"
            and d["family"] == F and d["registered_basis"] == "VP03_final17"
            and d["boundary_solver"] == "masters" and d["top_sector"] == 127
            and d["index_count"] == 12 and d["actual_reduction_proven"] is False
            and d["global_independence_proven"] is False
            and d["registry_mutated"] is False and d["solver_executed"] is False, "Inventory identity")
    base, union = set(d["baseline"]), set(d["union"])
    require(len(base) == len(d["baseline"]) == 17 and len(union) == len(d["union"]) == 37,
            "Inventory target counts")
    named = {row["seed"]: (base - set(row["missing"])) | set(row["extra"])
             for row in d["boundaries"]}
    rows, extra, groups = classify(base, named, 12, 127)
    require(rows == d["boundaries"] and extra == d["extra_integrals"]
            and groups == d["extra_groups"] and union == base | named["r7s4d0"],
            "Inventory integral mismatch")
    require(d["later_review"]["matches_historical"] is True and d["union_evidence"]["matches_union"] is True,
            "Historical evidence mismatch")
    require(len(d["historical_evidence"]) == 6
            and {p["seed"] for p in d["projects"]} == {"r7s3d0","r8s3d0","r7s4d0","r7s3d1"}
            and len(d["projects"]) == 4, "Historical project scope")
    for p in d["projects"]:
        expected = base if p["seed"] == "r7s3d0" else named[p["seed"]]
        require(p["raw_master_match"] is True and p["raw_master_count"] == len(expected)
                and not p["raw_only"] and not p["copy_only"] and p["jobs_matches_current_recursive_render"]
                and p["family_config_matches_current_render"] and p["kinematics_matches_current_render"]
                and p["issues"] == ["missing: standard_guard_exit.json"]
                and len(p["logs"]) == 2 and all(x["completion_marker_only"] for x in p["logs"]),
                "Historical project mismatch")
    require(all(x["d"] == 1 and x["integral"].split("[")[1].split(",")[3] == "2"
                and x["physical_subsector"] for x in extra), "Dot pattern mismatch")
    require(Counter(x["s"] for x in extra) == {1:14,2:5,3:1}, "Numerator pattern")
    for x in union:
        q = describe(x,12,127)
        require(q["physical_subsector"] and q["r"] <= 8 and q["s"] <= 4 and q["d"] <= 1,
                "Mandatory outside joint envelope")
    return {"seed": "r8s4d1", "top_sector": 127, "mandatory": sorted(union),
            "preferred": sorted(base), "solver": "masters",
            "extra_sector_counts": dict(sorted(Counter(str(x["sector"]) for x in extra).items()))}


def historical_pins(root, d, inventory, review):
    out = root / "output"
    pins = {str(inventory): SHA}
    require(d["prior_sha256"] == PRIOR_SHA, "Prior report pin mismatch")
    entries = d["historical_evidence"] + [d["later_review"], d["union_evidence"],
        {"path": str(inventory.parent/PRIOR), "sha256": PRIOR_SHA}]
    for p in d["projects"]:
        entries += [{"path":k,"sha256":v} for k,v in p["files"].items()]
    for row in entries:
        path = review.scoped(row["path"], out)
        h = row["sha256"]
        require(str(path) not in pins or pins[str(path)] == h, "Conflicting historical hash")
        pins[str(path)] = h
    return pins


def verify_pins(pins):
    for path,h in pins.items():
        require(digest(Path(path)) == h, "Evidence changed: " + path)


def state(project, plan, api, spec):
    if not project.exists():
        return "NEW", None
    from examples.three_loop_stage5_vp05_s_local_candidate_check import ordinary_path
    ordinary_path(project)
    receipt = read(project / RECEIPT)
    require(receipt["plan"] == plan and receipt["inventory_sha256"] == SHA
            and set(receipt["inputs"]) == set(INPUTS), "Input receipt mismatch")
    for name,h in receipt["inputs"].items():
        ordinary_path(project / name)
        require(digest(project / name) == h, "Input changed: " + name)
    expected_jobs = api.render_jobs_yaml(spec,api.Seed(8,4,1),solver="masters",
                      mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt")
    require((project/"jobs.yaml").read_text(encoding="utf-8") == expected_jobs, "Unexpected job")
    for name,key in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
        require((project/name).read_text(encoding="utf-8").splitlines() == plan[key], "Target mismatch")
    require(not (project/"standard_guard_running.lock").exists(), "Active guard")
    guard = project/"standard_guard_exit.json"
    if not guard.exists():
        files = {p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}
        require(files == set(INPUTS)|{RECEIPT}, "Preserve interrupted/unreceipted project")
        return "PREPARED", None
    q = read(guard)
    detail = {"guard":q,"guard_sha256":digest(guard)}
    if not q.get("success"):
        return "STOPPED", detail
    require(q.get("success") is True and q.get("kira_returncode") == 0
            and q.get("reason") == "kira_exit" and q.get("mirror_failures") == 0, "Guard completion")
    log = project/LOG
    require(log_status(log)["completion_marker_only"], "Completion log invalid")
    path, actual = api.find_master_list(project,F)
    actual, base = set(actual), set(plan["preferred"])
    detail.update(actual_count=len(actual), exact_set_match=actual==base,
                  actual_masters=sorted(actual),missing=sorted(base-actual),extra=sorted(actual-base),
                  master_source=str(path),master_sha256=digest(path),log_sha256=digest(log))
    return "COMPLETED", detail


def run(args):
    from examples import three_loop_master_basis_batch_controller as c
    from examples import three_loop_stage4_promotion_review as review
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop import master_basis_api as api
    from three_loop.master_basis_batch import atomic_json
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    start = time.monotonic()
    inventory = review.scoped(c.AUDIT_DIR/NAME,c.AUDIT_DIR)
    require(digest(inventory) == SHA, "Inventory hash mismatch")
    old = read(inventory)
    plan = validate_inventory(old)
    pins = historical_pins(c.ROOT,old,inventory,review)
    verify_pins(pins)
    c._cache_registry_once()
    schedule = build_master_basis_schedule(load_topologies())
    require(schedule["audit_pass"] and schedule["master_basis_complete_family_count"] == 45
            and schedule["complete_diagram_coverage"] == 72
            and schedule["open_mathematical_reviews"] == [F]
            and not c._load_deferred()["active"], "Registry coverage")
    spec = api.build_family_spec(F)
    require(api.build_family_spec("VP05_full").master_basis_id == "VP05_final63", "VP05 basis changed")
    require(spec.master_basis_id == "VP03_final17" and spec.top_sector == 127
            and len(spec.propagators) == 12, "Family specification")
    no_wsl_solver_or_guard()
    project = c.ROOT/"output"/"kira_vp03_full_stage5_joint_union_r8s4d1"
    st,detail = state(project,plan,api,spec)
    report = c.AUDIT_DIR/f"three_loop_stage5_vp03_joint_union_{time.time_ns()}.json"
    print("VP03_JOINT_UNION_PLAN",json.dumps({"seed":plan["seed"],"top_sector":127,
          "mandatory":37,"preferred":17,"extra_sector_counts":plan["extra_sector_counts"]}),flush=True)
    if st == "NEW":
        require(shutil.disk_usage(c.ROOT).free >= 50_000_000_000, "SSD reserve")
        project.mkdir(exist_ok=False)
        api.export_kira_project(spec,project,seed=api.Seed(8,4,1),solver="masters",
            mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt",clean=False)
        for name,key in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
            (project/name).write_text("\n".join(plan[key])+"\n",encoding="utf-8",newline="\n")
        atomic_json(project/RECEIPT,{"plan":plan,"inventory_sha256":SHA,
                                    "inputs":{name:digest(project/name) for name in INPUTS}})
        st,detail = state(project,plan,api,spec)
    def save():
        atomic_json(report,{"schema_version":1,"status":STATUS,"state":st,"detail":detail,
             "project":str(project),"plan":plan,"historical_pins":pins,
             "input_receipt_sha256":digest(project/RECEIPT),
             "actual_reduction_proven":False,"global_independence_proven":False,
             "registry_mutated":False,"elapsed_s":time.monotonic()-start})
        print("VP03_JOINT_UNION_REPORT",str(report),flush=True)
        print(STATUS,json.dumps({"state":st,"detail":detail}),flush=True)
    save()
    if st == "PREPARED" and not args.prepare_only:
        no_wsl_solver_or_guard()
        rc = subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
             "--project",str(project.resolve()),"--log",LOG,"--seconds",str(args.seconds)],
             cwd=c.ROOT).returncode
        st,detail = state(project,plan,api,spec)
        require(st in ("STOPPED","COMPLETED") and (rc==0)==(st=="COMPLETED"), "Guard return mismatch")
    verify_pins(pins)
    save()
    return 2 if st == "STOPPED" else 0


def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    p=argparse.ArgumentParser()
    p.add_argument("--seconds",type=int,default=7200)
    p.add_argument("--prepare-only",action="store_true")
    args=p.parse_args()
    require(10 <= args.seconds <= 43200,"Time ceiling")
    with _controller_lock():
        return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
