"""Resumable stage-2 batch controller.

Modes:
  --plan     show pending steps and runtime estimate without executing Kira
  --status   show checkpoint summary
  --run      execute pending families sequentially
  --resume   auto-detect the first unfinished family and continue

Run/plan/resume may be capped by --max-families. The cap counts canonical
families, which are the actual Stage-2 execution units.

For each pending family the controller reuses completed seed audits, runs any
missing FireFly baseline/boundary seeds, evaluates the one-axis boundary audit,
and automatically enters the mandatory-union/candidate-closure rescue path when
needed. Candidate closure is always followed by the no-rerun completion audit;
this intentionally handles Kira/FireFly runs that completed but did not emit a
human-readable equation for every selected non-master target.

A successfully proven family is written as a promotion-ready audit artifact.
Source-code registry promotion remains a separate reviewed Git change so a long
unattended computation never edits the executable canonical registry itself.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import os
import hashlib
import uuid
import tempfile
from datetime import datetime, timedelta
import json
from pathlib import Path
import subprocess
import sys
import time

from three_loop.integral_family_classification import ROOT
import three_loop.master_basis_api as master_basis_api
from three_loop.master_basis_batch import (
    AUDIT_DIR,
    BatchStep,
    append_runtime,
    build_queue,
    estimate_queue,
    estimate_step,
    execution_families,
    family_steps,
    load_checkpoint,
    discover_seed_results,
    update_checkpoint,
)


def _fmt(seconds: float) -> str:
    seconds = max(0, int(seconds))
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, sec = divmod(rem, 60)
    if days:
        return f"{days}d {hours:02d}h {minutes:02d}m"
    if hours:
        return f"{hours}h {minutes:02d}m"
    if minutes:
        return f"{minutes}m {sec:02d}s"
    return f"{sec}s"


def _cache_registry_once() -> None:
    print("building canonical registry once ...", flush=True)
    cached = master_basis_api._global_registry()
    master_basis_api._global_registry = lambda: cached
    print("canonical registry ready", flush=True)


def _bat(name: str = "run_three_loop_master_basis_seed.bat") -> Path:
    return ROOT / name


class VerifiedGuardStop(Exception):
    """A current invocation's validated RAM/time stop receipt."""

    def __init__(self, message, project=None):
        super().__init__(message)
        self.project = project


class VerifiedClosureMismatch(Exception):
    """Completed guarded masters closure with new master representatives."""


class ProtectedExecutionStop(Exception):
    """Stop the entire batch; never enter fallback on this exception."""


def validate_closure_mismatch(family, baseline_tag, audit):
    """Read-only verification; neither changes candidates nor promotes a family."""
    from examples import three_loop_master_basis_candidate_closure as cc
    audit = Path(audit).resolve()
    data = _read_json(audit)
    if (data.get("family") != family or data.get("baseline_seed") != baseline_tag
            or data.get("solver") != "masters" or data.get("audit_pass") is not False
            or data.get("stable_under_one_axis_extensions") is not False):
        raise ValueError("Invalid audit identity/status")
    baseline = cc._parse_seed(baseline_tag)
    envelope = cc._parse_seed(data["candidate_envelope"])
    expected = AUDIT_DIR / (cc._stem(family, "masters", baseline, envelope) + "_audit.json")
    if audit != expected.resolve():raise ValueError("Unexpected audit path")
    manifest = _read_json(expected.with_name(expected.name.replace("_audit.json", "_manifest.json")))
    for key in ("family","baseline_seed","solver","candidate_envelope","candidate_master_file","candidate_master_count","closure_mode","closure_target_count"):
        if manifest.get(key) != data.get(key):raise ValueError("Manifest mismatch: " + key)
    candidate = cc._read_integrals(Path(data["candidate_master_file"]),family)
    if candidate != manifest["candidate_masters"] or len(candidate)!=data["candidate_master_count"]:
        raise ValueError("Candidate source mismatch")
    targets = manifest["closure_targets"]
    if len(targets)!=data["closure_target_count"] or not set(candidate)<=set(targets):
        raise ValueError("Invalid closure targets")
    rows = data["boundary_rows"]
    seeds = envelope.one_axis_extensions()
    if len(rows)!=3 or {row["seed"] for row in rows}!={seed.tag for seed in seeds}:
        raise ValueError("Boundary scope mismatch")
    new_found=False
    for seed in seeds:
        row=next(r for r in rows if r["seed"]==seed.tag)
        project=cc._project(family,"masters",baseline,seed)
        if "error" in row or Path(row["project"]).resolve()!=project.resolve():
            raise ValueError("Invalid boundary row")
        receipt=_read_json(project/"standard_guard_exit.json")
        if receipt.get("success") is not True or receipt.get("reason")!="kira_exit" or receipt.get("kira_returncode")!=0:
            raise ValueError("Boundary not completed")
        if cc._read_integrals(project/cc.MANDATORY_NAME,family)!=targets:
            raise ValueError("Mandatory targets changed")
        path,masters=master_basis_api.find_master_list(project,family)
        if Path(row["masters_final"]).resolve()!=path.resolve() or not masters or len(masters)!=row["master_count"]:
            raise ValueError("Master source mismatch")
        missing=sorted(set(candidate)-set(masters));new=sorted(set(masters)-set(candidate))
        if missing!=row["missing_candidate_masters"] or new!=row["new_masters"] or row["stable"]!=(not missing and not new):
            raise ValueError("Master comparison mismatch")
        new_found |= bool(new)
    if not new_found:raise ValueError("No new masters")
    return data


def _guarded_bat(cmd, family: str):
    with tempfile.TemporaryDirectory(prefix="stage2_guard_", dir=AUDIT_DIR) as tmp:
        event = Path(tmp) / "event.json"
        token = uuid.uuid4().hex
        env = {**os.environ, "QEDCALC_GUARD_TOKEN": token, "QEDCALC_GUARD_EVENT": str(event)}
        proc = subprocess.run(cmd, cwd=ROOT, env=env)
        if proc.returncode == 31:
            data = _read_json(event)
            audit = Path(str(data.get("audit", ""))).resolve()
            expected_prefix = "three_loop_" + family.lower() + "_masters_"
            if (len(cmd) != 7 or Path(cmd[3]).name != "run_three_loop_master_basis_candidate_closure.bat"
                    or data.get("token") != token or data.get("kind") != "closure_refinement"
                    or audit.parent != AUDIT_DIR.resolve()
                    or not audit.name.startswith(expected_prefix + cmd[5] + "_candidate_")
                    or not audit.name.endswith("_closure_audit.json")
                    or not audit.is_file()
                    or hashlib.sha256(audit.read_bytes()).hexdigest() != data.get("sha256")):
                raise ProtectedExecutionStop("Unverified refinement event")
            payload = _read_json(audit)
            rows = payload.get("boundary_rows", [])
            if (payload.get("family") != family or payload.get("baseline_seed") != cmd[5]
                    or payload.get("solver") != "masters" or payload.get("audit_pass") is not False
                    or len(rows) != 3 or not all(isinstance(row, dict) and "error" not in row
                        and not row.get("new_masters") and (row.get("stable") or row.get("refinement_candidate")) for row in rows)
                    or not any(row.get("refinement_candidate") for row in rows)):
                raise ProtectedExecutionStop("Invalid strict-subset audit")
            return proc
        if proc.returncode == 32:
            data = _read_json(event)
            audit = Path(str(data.get("audit", ""))).resolve()
            if (len(cmd) != 7 or Path(cmd[3]).name != "run_three_loop_master_basis_candidate_closure.bat"
                    or cmd[4] != family or cmd[6] != "masters"
                    or data.get("token") != token or data.get("kind") != "closure_new_masters"
                    or not audit.is_file() or hashlib.sha256(audit.read_bytes()).hexdigest() != data.get("sha256")):
                raise ProtectedExecutionStop("Unverified closure mismatch event")
            try:
                validate_closure_mismatch(family, cmd[5], audit)
            except Exception as exc:
                raise ProtectedExecutionStop("Invalid closure mismatch evidence: " + str(exc)) from exc
            raise VerifiedClosureMismatch(f"new masters in completed closure: {audit}; sha256={data['sha256']}")
        if proc.returncode == 125:
            data = _read_json(event)
            project = Path(str(data.get("project", ""))).resolve()
            receipt = project / "standard_guard_exit.json"
            if (data.get("token") != token or project.parent != (ROOT / "output").resolve()
                    or not project.name.startswith("kira_" + family.lower() + "_")
                    or not receipt.is_file()
                    or hashlib.sha256(receipt.read_bytes()).hexdigest() != data.get("receipt_sha256")):
                raise ProtectedExecutionStop("Unverified guard stop; inspect current invocation")
            result = _read_json(receipt)
            if (result.get("success") is not False or result.get("reason") != data.get("reason")
                    or result.get("reason") not in ("ram_stop", "time_stop")
                    or result.get("kira_returncode") not in (-15, -9)):
                raise ProtectedExecutionStop("Invalid guard receipt")
            raise VerifiedGuardStop(f"{result['reason']}: {project}", project)
        if proc.returncode == 126 or event.exists():
            raise ProtectedExecutionStop("Protected project/global resource stop; review before retry")
        if proc.returncode != 0:
            raise ProtectedExecutionStop(f"Unclassified BAT failure exit={proc.returncode}: {family}")
        return proc


def _run_step(step: BatchStep) -> int:
    cmd = ["cmd.exe", "/d", "/c", str(_bat()), step.family, step.seed.tag, step.solver]
    est = estimate_step(step)
    eta = datetime.now().astimezone() + timedelta(seconds=est["median_s"])
    print("\n=== RUN", step.key, "===", flush=True)
    print(
        f"estimate: median~{_fmt(est['median_s'])} "
        f"range~{_fmt(est['low_s'])}..{_fmt(est['high_s'])} "
        f"median finish~{eta.strftime('%Y-%m-%d %H:%M %Z')}",
        flush=True,
    )
    start = time.perf_counter()
    update_checkpoint(step, status="running")
    try:
        proc = _guarded_bat(cmd, step.family)
    except (VerifiedGuardStop, VerifiedClosureMismatch, ProtectedExecutionStop) as exc:
        update_checkpoint(step, status="guard-stopped" if isinstance(exc, VerifiedGuardStop) else "review-required", elapsed_s=time.perf_counter()-start, detail=str(exc))
        raise
    elapsed = time.perf_counter() - start
    spec = master_basis_api.build_family_spec(step.family)
    append_runtime({
        "family": step.family,
        "phase": step.phase,
        "phase_class": "baseline" if step.phase == "baseline" else "boundary",
        "seed": step.seed.tag,
        "solver": step.solver,
        "elapsed_s": elapsed,
        "topology": spec.topology_family,
        "unique_physical": spec.unique_physical_count,
        "auxiliary_count": spec.auxiliary_count,
        "top_sector": spec.top_sector,
        "exit_code": proc.returncode,
    })
    update_checkpoint(
        step,
        status="pass" if proc.returncode == 0 else "fail",
        elapsed_s=elapsed,
        detail=f"exit_code={proc.returncode}",
    )
    print(f"=== END {step.key}: exit={proc.returncode} elapsed={_fmt(elapsed)} ===", flush=True)
    return int(proc.returncode)


def _boundary_audit_path(family: str, baseline_tag: str, solver: str = "masters") -> Path:
    return AUDIT_DIR / f"three_loop_{family.lower()}_{solver}_{baseline_tag}_boundary_aggregate_audit.json"


def _run_boundary_audit(family: str, baseline_tag: str, solver: str = "masters") -> tuple[int, dict]:
    cmd = [
        sys.executable,
        "-m",
        "examples.three_loop_master_basis_boundary_audit",
        "--family", family,
        "--baseline-seed", baseline_tag,
        "--solver", solver,
    ]
    proc = subprocess.run(cmd, cwd=ROOT)
    path = _boundary_audit_path(family, baseline_tag, solver)
    payload = {}
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            payload = {}
    return int(proc.returncode), payload


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except Exception:
        return {}


def _single_audit(pattern: str) -> tuple[Path | None, dict]:
    hits = sorted(AUDIT_DIR.glob(pattern))
    if not hits:
        return None, {}

    # Prefer the newest *passing* artifact. A later interrupted/failed rerun
    # must never hide an earlier scientifically valid audit and force an
    # unnecessary expensive Kira recomputation.
    parsed: list[tuple[Path, dict]] = [(path, _read_json(path)) for path in hits]
    passing = [(path, data) for path, data in parsed if data.get("audit_pass") is True]
    if passing:
        return max(passing, key=lambda item: item[0].stat().st_mtime)

    # If nothing passes, return the newest artifact for diagnostics.
    return max(parsed, key=lambda item: item[0].stat().st_mtime)


def _run_bat_stage(
    family: str,
    baseline_tag: str,
    *,
    bat_name: str,
    phase: str,
    phase_class: str,
    solver: str = "firefly",
    tolerate_nonzero: bool = False,
) -> int:
    step = BatchStep(family, phase, master_basis_api.Seed(
        int(baseline_tag.split("s", 1)[0][1:]),
        int(baseline_tag.split("s", 1)[1].split("d", 1)[0]),
        int(baseline_tag.rsplit("d", 1)[1]),
    ), solver)
    cmd = ["cmd.exe", "/d", "/c", str(_bat(bat_name)), family, baseline_tag, solver]
    print(f"\n=== RUN {family}:{phase} via {bat_name} ===", flush=True)
    start = time.perf_counter()
    update_checkpoint(step, status="running")
    try:
        proc = _guarded_bat(cmd, step.family)
    except (VerifiedGuardStop, ProtectedExecutionStop) as exc:
        update_checkpoint(step, status="guard-stopped" if isinstance(exc, VerifiedGuardStop) else "review-required", elapsed_s=time.perf_counter()-start, detail=str(exc))
        raise
    elapsed = time.perf_counter() - start
    spec = master_basis_api.build_family_spec(family)
    append_runtime({
        "family": family,
        "phase": phase,
        "phase_class": phase_class,
        "seed": baseline_tag,
        "solver": solver,
        "elapsed_s": elapsed,
        "topology": spec.topology_family,
        "unique_physical": spec.unique_physical_count,
        "auxiliary_count": spec.auxiliary_count,
        "top_sector": spec.top_sector,
        "exit_code": proc.returncode,
    })
    status = "pass" if proc.returncode == 0 else ("soft-fail" if tolerate_nonzero else "fail")
    update_checkpoint(step, status=status, elapsed_s=elapsed, detail=f"exit_code={proc.returncode}")
    print(
        f"=== END {family}:{phase}: exit={proc.returncode} elapsed={_fmt(elapsed)} ===",
        flush=True,
    )
    return int(proc.returncode)


def _record_promotion_ready(
    family: str,
    baseline_tag: str,
    *,
    basis_count: int,
    basis_source: str,
    proof_mode: str,
    proof_audit: str,
) -> Path:
    proposed = family.removesuffix("_full") + f"_final{basis_count}"
    path = AUDIT_DIR / f"three_loop_{family.lower()}_promotion_ready.json"
    payload = {
        "schema_version": 1,
        "stage": "master_basis_promotion_ready",
        "family": family,
        "baseline_seed": baseline_tag,
        "proposed_master_basis_id": proposed,
        "master_count": int(basis_count),
        "master_basis_source": basis_source,
        "proof_mode": proof_mode,
        "proof_audit": proof_audit,
        "audit_pass": True,
        "registry_promotion_pending_review": True,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    synthetic = BatchStep(
        family,
        "family-ready",
        master_basis_api.build_family_spec(family).baseline_seed,
        "masters",
    )
    update_checkpoint(
        synthetic,
        status="pass",
        detail=f"{proposed}; proof={proof_mode}; artifact={path}",
    )
    print(f"PROMOTION READY: {family} -> {proposed}", flush=True)
    print(f"promotion-ready audit: {path}", flush=True)
    return path


def _seed_from_tag(tag: str) -> master_basis_api.Seed:
    left, d_text = tag.rsplit("d", 1)
    r_text, s_text = left.split("s", 1)
    return master_basis_api.Seed(int(r_text[1:]), int(s_text), int(d_text))


def _latest_refinement_audit(family: str, baseline_tag: str) -> tuple[Path | None, dict]:
    hits = sorted(AUDIT_DIR.glob(
        f"three_loop_{family.lower()}_firefly_{baseline_tag}_union_*_refinement_reduction_audit.json"
    ))
    passing = []
    for path in hits:
        data = _read_json(path)
        if data.get("audit_pass") and data.get("stage") == "master_basis_candidate_refinement":
            passing.append((path, data))
    return max(passing, key=lambda item: item[0].stat().st_mtime) if passing else (None, {})


def _refine_candidate_from_reaudit(
    family: str,
    baseline_tag: str,
    reaudit_path: Path,
    reaudit: dict,
    current_candidate_count: int,
) -> tuple[Path | None, dict]:
    """Promote a strictly smaller completed boundary master set to next candidate."""
    eligible = []
    for row in reaudit.get("boundary_rows", []):
        if not isinstance(row, dict):
            continue
        try:
            count = int(row.get("master_count", 0))
        except Exception:
            continue
        if count <= 0 or count >= current_candidate_count:
            continue
        if not row.get("kira_completed"):
            continue
        if row.get("missing_mandatory_targets") or row.get("extra_mandatory_targets"):
            continue
        if row.get("extra_masters"):
            continue
        if row.get("master_source_mode") != "masters.final":
            continue
        source = Path(str(row.get("masters_final") or ""))
        if not source.exists():
            continue
        eligible.append((count, str(row.get("seed") or ""), source, row))

    if not eligible:
        return None, {}

    count, seed_tag, source, row = min(eligible, key=lambda item: (item[0], item[1]))
    seed = _seed_from_tag(seed_tag)
    masters = master_basis_api.parse_masters_final(source, family)
    if len(masters) != count:
        print(
            f"REFINE STOP: {family} {seed_tag} expected {count} masters but parsed {len(masters)}",
            flush=True,
        )
        return None, {}

    copy_path = AUDIT_DIR / (
        f"{family.lower()}_firefly_{baseline_tag}_union_{seed_tag}_refined_masters.txt"
    )
    copy_path.write_text("\n".join(masters) + "\n", encoding="utf-8", newline="\n")

    # Preserve the original union target source; only the candidate basis and
    # common envelope are tightened.
    _, prior = _single_audit(
        f"three_loop_{family.lower()}_firefly_{baseline_tag}_union_*_reduction_audit.json"
    )
    source_targets = str(
        reaudit.get("source_union_target_file")
        or prior.get("source_target_file")
        or ""
    )
    target_count = int(
        reaudit.get("union_target_count")
        or prior.get("mandatory_target_count")
        or 0
    )
    if not source_targets or target_count <= 0:
        return None, {}

    path = AUDIT_DIR / (
        f"three_loop_{family.lower()}_firefly_{baseline_tag}_union_{seed_tag}_"
        "refinement_reduction_audit.json"
    )
    payload = {
        "schema_version": 1,
        "stage": "master_basis_candidate_refinement",
        "family": family,
        "baseline_seed": baseline_tag,
        "solver": "firefly",
        "source_target_file": source_targets,
        "mandatory_target_count": target_count,
        "required_envelope": seed_tag,
        "candidate_master_count": len(masters),
        "candidate_masters": masters,
        "candidate_master_copy": str(copy_path),
        "refined_from_reaudit": str(reaudit_path),
        "refined_from_boundary_seed": seed_tag,
        "refined_from_master_source": str(source),
        "audit_pass": True,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"REFINE CANDIDATE: {family} {current_candidate_count} -> {len(masters)} "
        f"masters at envelope {seed_tag}",
        flush=True,
    )
    print(f"refinement audit: {path}", flush=True)
    return path, payload


def _ensure_firefly_union_targets(family: str, baseline_tag: str) -> None:
    """Seed FireFly fallback with the already-audited masters union target list."""
    firefly = AUDIT_DIR / (
        f"{family.lower()}_firefly_{baseline_tag}_master_union_targets.txt"
    )
    if firefly.exists():
        return
    masters = AUDIT_DIR / (
        f"{family.lower()}_masters_{baseline_tag}_master_union_targets.txt"
    )
    if not masters.exists():
        return
    firefly.write_text(
        masters.read_text(encoding="utf-8", errors="replace"),
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"{family}: copied masters union targets for FireFly fallback: {firefly}",
        flush=True,
    )


def _run_union_rescue_firefly(family: str, baseline_tag: str) -> int:
    _ensure_firefly_union_targets(family, baseline_tag)
    refinement_path, refinement = _latest_refinement_audit(family, baseline_tag)

    if refinement_path:
        print(
            f"{family}: reusing refined candidate basis from {refinement_path}",
            flush=True,
        )
        union_path, union = refinement_path, refinement
    else:
        code = _run_bat_stage(
            family,
            baseline_tag,
            bat_name="run_three_loop_master_basis_union_reduction.bat",
            phase="union-reduction",
            phase_class="union",
        )
        if code:
            return code

        union_path, union = _single_audit(
            f"three_loop_{family.lower()}_firefly_{baseline_tag}_union_*_reduction_audit.json"
        )
        if not union_path or not union.get("audit_pass"):
            print(f"STOP: union reduction audit missing/failed for {family}", flush=True)
            return 21

    # Some families require more than one refinement round. Each failed
    # authoritative closure may expose a strictly smaller valid master set at a
    # tested boundary. Promote that set to the next candidate and close again.
    for refinement_round in range(1, 8):
        current_count = int(union.get("candidate_master_count", 0))
        if current_count <= 0:
            print(f"STOP: invalid candidate count for {family}", flush=True)
            return 23

        closure_code = _run_bat_stage(
            family,
            baseline_tag,
            bat_name="run_three_loop_master_basis_candidate_closure.bat",
            phase=f"candidate-closure-r{refinement_round}",
            phase_class="closure",
            tolerate_nonzero=True,
        )
        if closure_code:
            print(
                f"{family}: candidate closure returned {closure_code}; "
                "running no-rerun completion audit before deciding failure.",
                flush=True,
            )

        reaudit_code = _run_bat_stage(
            family,
            baseline_tag,
            bat_name="run_three_loop_master_basis_candidate_closure_reaudit.bat",
            phase=f"candidate-closure-reaudit-r{refinement_round}",
            phase_class="closure-audit",
            tolerate_nonzero=True,
        )

        reaudit_path, reaudit = _single_audit(
            f"three_loop_{family.lower()}_firefly_{baseline_tag}_candidate_*_closure_reaudit.json"
        )
        if (
            reaudit_path
            and reaudit.get("audit_pass")
            and reaudit.get("stable_under_one_axis_extensions")
        ):
            source = str(union.get("candidate_master_copy") or "")
            if not source:
                print(f"STOP: invalid candidate basis metadata for {family}", flush=True)
                return 23
            _record_promotion_ready(
                family,
                baseline_tag,
                basis_count=current_count,
                basis_source=source,
                proof_mode="iterative-mandatory-union-plus-no-rerun-closure",
                proof_audit=str(reaudit_path),
            )
            return 0

        if not reaudit_path:
            print(f"STOP: no closure re-audit artifact for {family}", flush=True)
            return reaudit_code or 22

        refined_path, refined = _refine_candidate_from_reaudit(
            family,
            baseline_tag,
            reaudit_path,
            reaudit,
            current_count,
        )
        if not refined_path:
            print(
                f"STOP: authoritative closure failed and exposed no strictly smaller "
                f"candidate basis for {family}",
                flush=True,
            )
            return reaudit_code or 22

        union_path, union = refined_path, refined

    print(f"STOP: candidate refinement exceeded 7 rounds for {family}", flush=True)
    return 27


def _refine_masters_candidate_from_closure(
    family: str,
    baseline_tag: str,
    closure_path: Path,
    closure: dict,
    current_count: int,
) -> tuple[Path | None, dict]:
    """Promote a strict initiate-only boundary subset to the next candidate."""
    eligible = []
    for row in closure.get("boundary_rows", []):
        if not isinstance(row, dict) or not row.get("refinement_candidate"):
            continue
        if row.get("new_masters"):
            continue
        try:
            count = int(row.get("master_count", 0))
        except Exception:
            continue
        if count <= 0 or count >= current_count:
            continue
        seed_tag = str(row.get("seed") or "")
        project = Path(str(row.get("project") or ""))
        if not seed_tag or not project.exists():
            continue
        eligible.append((count, seed_tag, project, row))

    if not eligible:
        return None, {}

    # If more than one boundary exposes a refinement, prefer the smallest set;
    # ties are deterministic by seed tag.
    count, seed_tag, project, row = min(eligible, key=lambda item: (item[0], item[1]))

    envelope = str(closure.get("candidate_envelope") or "")
    manifest = AUDIT_DIR / (
        f"three_loop_{family.lower()}_masters_{baseline_tag}_"
        f"candidate_{envelope}_closure_manifest.json"
    )
    manifest_data = _read_json(manifest)
    closure_targets = manifest_data.get("closure_targets", [])
    if not isinstance(closure_targets, list) or not closure_targets:
        print(f"REFINE STOP: missing closure targets in {manifest}", flush=True)
        return None, {}

    try:
        masters_path, masters, source_mode = master_basis_api.find_or_infer_masters(
            project,
            family,
            mandatory_targets=[str(x) for x in closure_targets],
        )
    except Exception as exc:
        print(f"REFINE STOP: cannot recover {family} {seed_tag} masters: {exc}", flush=True)
        return None, {}

    if len(masters) != count:
        print(
            f"REFINE STOP: {family} {seed_tag} expected {count} masters "
            f"but recovered {len(masters)}",
            flush=True,
        )
        return None, {}

    copy_path = AUDIT_DIR / (
        f"{family.lower()}_masters_{baseline_tag}_union_{seed_tag}_refined_masters.txt"
    )
    copy_path.write_text("\n".join(masters) + "\n", encoding="utf-8", newline="\n")

    source_targets = str(closure.get("source_union_target_file") or "")
    target_count = int(closure.get("union_target_count") or 0)
    if not source_targets or target_count <= 0:
        return None, {}

    path = AUDIT_DIR / (
        f"three_loop_{family.lower()}_masters_{baseline_tag}_union_{seed_tag}_"
        "refinement_reduction_audit.json"
    )
    payload = {
        "schema_version": 1,
        "stage": "master_basis_candidate_refinement",
        "family": family,
        "baseline_seed": baseline_tag,
        "solver": "masters",
        "source_target_file": source_targets,
        "mandatory_target_count": target_count,
        "required_envelope": seed_tag,
        "candidate_master_count": len(masters),
        "candidate_masters": masters,
        "candidate_master_copy": str(copy_path),
        "refined_from_closure_audit": str(closure_path),
        "refined_from_boundary_seed": seed_tag,
        "refined_from_master_source": str(masters_path),
        "master_source_mode": source_mode,
        "audit_pass": True,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"MASTERS REFINE CANDIDATE: {family} {current_count} -> {len(masters)} "
        f"masters at envelope {seed_tag}",
        flush=True,
    )
    print(f"masters refinement audit: {path}", flush=True)
    return path, payload


def _recover_masters_refinement_from_existing_closure(
    family: str,
    baseline_tag: str,
) -> tuple[Path | None, dict]:
    """Recover a refined masters candidate directly from an existing closure audit.

    This is intentionally checked before any union rerun. A failed closure audit
    may already contain the scientifically useful strict-subset signal needed to
    advance the common envelope. Recomputing the union in that situation is both
    expensive and unnecessary.
    """
    hits = sorted(
        AUDIT_DIR.glob(
            f"three_loop_{family.lower()}_masters_{baseline_tag}_"
            "candidate_*_closure_audit.json"
        ),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for closure_path in hits:
        closure = _read_json(closure_path)
        try:
            current_count = int(closure.get("candidate_master_count", 0))
        except Exception:
            current_count = 0
        if current_count <= 0:
            continue
        refined_path, refined = _refine_masters_candidate_from_closure(
            family,
            baseline_tag,
            closure_path,
            closure,
            current_count,
        )
        if refined_path and refined.get("audit_pass"):
            print(
                f"{family}: recovered masters refinement directly from existing "
                f"closure audit: {refined_path}",
                flush=True,
            )
            return refined_path, refined
    return None, {}


def _run_union_rescue(family: str, baseline_tag: str) -> int:
    """Masters-first union/closure rescue with iterative refinement and FireFly fallback."""

    # Highest priority: recover any already-proven strict-subset refinement from
    # an existing closure audit. This prevents a later union-stage rerun failure
    # from hiding valuable closure work (e.g. VP05 64 -> 63).
    recovered_path, recovered = _recover_masters_refinement_from_existing_closure(
        family, baseline_tag
    )
    if recovered_path:
        union_path, union = recovered_path, recovered
    else:
        union_path, union = _single_audit(
            f"three_loop_{family.lower()}_masters_{baseline_tag}_union_*_reduction_audit.json"
        )
        if not union_path or not union.get("audit_pass"):
            code = _run_bat_stage(
                family,
                baseline_tag,
                bat_name="run_three_loop_master_basis_union_reduction.bat",
                phase="union-reduction",
                phase_class="union",
                solver="masters",
            )
            if code:
                print(
                    f"{family}: initiate-only union failed; falling back to FireFly union rescue.",
                    flush=True,
                )
                return _run_union_rescue_firefly(family, baseline_tag)
            union_path, union = _single_audit(
                f"three_loop_{family.lower()}_masters_{baseline_tag}_union_*_reduction_audit.json"
            )

    if not union_path or not union.get("audit_pass"):
        print(
            f"{family}: initiate-only union audit missing/failed; falling back to FireFly.",
            flush=True,
        )
        return _run_union_rescue_firefly(family, baseline_tag)

    for refinement_round in range(1, 8):
        current_count = int(union.get("candidate_master_count", 0))
        source = str(union.get("candidate_master_copy") or "")
        if current_count <= 0 or not source:
            print(
                f"{family}: invalid initiate-only candidate metadata; falling back to FireFly.",
                flush=True,
            )
            return _run_union_rescue_firefly(family, baseline_tag)

        envelope = str(union.get("required_envelope") or "")
        closure_path, closure = _single_audit(
            f"three_loop_{family.lower()}_masters_{baseline_tag}_"
            f"candidate_{envelope}_closure_audit.json"
        )
        if not (
            closure_path
            and closure.get("audit_pass")
            and closure.get("stable_under_one_axis_extensions")
        ):
            code = _run_bat_stage(
                family,
                baseline_tag,
                bat_name="run_three_loop_master_basis_candidate_closure.bat",
                phase=f"candidate-closure-r{refinement_round}",
                phase_class="closure",
                solver="masters",
                tolerate_nonzero=True,
            )
            closure_path, closure = _single_audit(
                f"three_loop_{family.lower()}_masters_{baseline_tag}_"
                f"candidate_{envelope}_closure_audit.json"
            )

            if not (
                closure_path
                and closure.get("audit_pass")
                and closure.get("stable_under_one_axis_extensions")
            ):
                if closure_path:
                    refined_path, refined = _refine_masters_candidate_from_closure(
                        family,
                        baseline_tag,
                        closure_path,
                        closure,
                        current_count,
                    )
                    if refined_path:
                        union_path, union = refined_path, refined
                        continue

                print(
                    f"STOP: {family} initiate-only candidate closure is incomplete or "
                    "unstable and exposed no usable strict-subset refinement. "
                    "Preserving all masters results; do not fall back to FireFly automatically.",
                    flush=True,
                )
                print(
                    f"Retry with --resume after diagnosing the failed masters boundary; "
                    "completed/reusable closure projects will be skipped.",
                    flush=True,
                )
                return code or 29

        _record_promotion_ready(
            family,
            baseline_tag,
            basis_count=current_count,
            basis_source=source,
            proof_mode="masters-initiate-union-plus-iterative-one-axis-closure",
            proof_audit=str(closure_path),
        )
        return 0

    print(f"STOP: masters candidate refinement exceeded 7 rounds for {family}", flush=True)
    return 28


def _promotion_ready_path(family: str) -> Path:
    return AUDIT_DIR / f"three_loop_{family.lower()}_promotion_ready.json"


def _family_is_ready(family: str) -> bool:
    payload = _read_json(_promotion_ready_path(family))
    if (
        payload.get("audit_pass")
        and payload.get("stage") == "master_basis_promotion_ready"
        and payload.get("family") == family
    ):
        return True

    baseline = master_basis_api.build_family_spec(family).baseline_seed
    step = BatchStep(family, "family-ready", baseline, "firefly")
    prior = load_checkpoint().get("steps", {}).get(step.key, {})
    return prior.get("status") == "pass"


DEFERRED_PATH = AUDIT_DIR / "three_loop_master_basis_deferred.json"
CONTROL_LOCK = AUDIT_DIR / "three_loop_master_basis_controller.lock"


@contextmanager
def _controller_lock():
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    with CONTROL_LOCK.open("x", encoding="utf-8") as f:
        f.write(str(os.getpid()) + "\n")
    try:
        yield
    finally:
        CONTROL_LOCK.unlink()


def _load_deferred() -> dict:
    if not DEFERRED_PATH.exists():
        return {"schema_version": 1, "active": {}, "history": []}
    data = _read_json(DEFERRED_PATH)
    if (data.get("schema_version") != 1 or not isinstance(data.get("active"), dict)
            or not isinstance(data.get("history"), list)
            or any(not isinstance(v, dict) or not isinstance(v.get("reason"), str)
                   for v in data["active"].values())):
        raise RuntimeError("Invalid deferral ledger; preserve and review")
    return data


def _change_deferral(family: str, reason: str | None) -> None:
    from three_loop.master_basis_batch import atomic_json
    if family not in execution_families():
        raise ValueError("Not a scheduled canonical family: " + family)
    data = _load_deferred()
    active = data["active"]
    if reason is None:
        if family not in active:
            raise ValueError("Family is not deferred: " + family)
        old = active.pop(family)
        event = {"family": family, "action": "release", "previous": old}
    else:
        if not reason.strip():
            raise ValueError("Deferral requires a reason")
        if _family_is_ready(family):
            raise ValueError("Family already promotion-ready: " + family)
        if family in active:
            print("ALREADY DEFERRED:", family, active[family], flush=True)
            return
        active[family] = {"reason": reason.strip(), "time": datetime.now().astimezone().isoformat()}
        event = {"family": family, "action": "defer", **active[family]}
    event["event_time"] = datetime.now().astimezone().isoformat()
    data["history"].append(event)
    atomic_json(DEFERRED_PATH, data)
    print("DEFERRAL EVENT:", json.dumps(event, ensure_ascii=False), flush=True)


def _show_deferred() -> int:
    active = _load_deferred()["active"]
    pending = [f for f in execution_families() if f in active and not _family_is_ready(f)]
    print("deferred unfinished families:", len(pending))
    for family in pending:
        print("  DEFERRED", family, active[family]["reason"])
    return len(pending)


def _select_families(
    start_family: str | None,
    max_families: int | None,
    *,
    skip_ready: bool = True,
) -> tuple[list[str], int]:
    if max_families is not None and max_families <= 0:
        raise ValueError("max_families must be a positive integer")

    families = list(execution_families())
    if start_family:
        if start_family not in families:
            raise ValueError(f"start family is not pending: {start_family}")
        families = families[families.index(start_family):]

    if skip_ready:
        families = [family for family in families if not _family_is_ready(family)]

    deferred = _load_deferred()["active"]
    families = [family for family in families if family not in deferred]

    if max_families is not None:
        families = families[:max_families]

    diagram_count = sum(
        len(master_basis_api.build_family_spec(family).diagrams)
        for family in families
    )
    return families, diagram_count


def _queue_for_families(families: list[str]) -> list[BatchStep]:
    if not families:
        return []
    allowed = set(families)
    queue = build_queue(start_family=families[0])
    return [step for step in queue if step.family in allowed]


def _auto_resume_family() -> str | None:
    families, _ = _select_families(None, None, skip_ready=True)
    return families[0] if families else None


def show_plan(start_family: str | None, max_families: int | None) -> None:
    families, diagram_count = _select_families(start_family, max_families)
    queue = _queue_for_families(families)
    estimate = estimate_queue(queue)
    print("QEDCalc master-basis batch plan")
    _show_deferred()
    print(f"selected families: {len(families)}")
    print(f"selected canonical families: {len(families)}" + (
        f" / max {max_families}" if max_families is not None else ""
    ))
    print(f"covered diagrams in selected families: {diagram_count}")
    if families:
        print(f"first family: {families[0]}")
        print(f"last family: {families[-1]}")
    pending_keys = {step.key for step in queue}
    existing = discover_seed_results()
    checkpoint = load_checkpoint().get("steps", {})
    reused = []
    for family in families:
        for step in family_steps(family):
            if step.key in pending_keys:
                continue
            prior = checkpoint.get(step.key, {})
            if prior.get("status") == "pass":
                reused.append((step, "checkpoint", str(prior.get("detail") or "")))
                continue
            hit = existing.get((step.family, step.seed.tag, step.solver))
            if hit:
                reused.append((step, "audit", str(hit.get("path") or "")))
    print(f"reused completed seed steps: {len(reused)}")
    for step, source_kind, source in reused:
        print(
            f"  REUSE {step.family:12s} {step.phase:10s} {step.seed.tag:8s} "
            f"{step.solver:8s} via {source_kind}: {source}"
        )
    print(f"pending executable seed steps: {estimate['step_count']}")
    for row in estimate["steps"]:
        est = row["estimate"]
        print(
            f"  {row['family']:12s} {row['phase']:10s} {row['seed_tag']:8s} "
            f"{row['solver']:8s}  median~{_fmt(est['median_s'])} "
            f"range~{_fmt(est['low_s'])}..{_fmt(est['high_s'])}"
        )
    print("estimated remaining seed-compute wall time:")
    print(f"  low    {_fmt(estimate['total_low_s'])}")
    print(f"  median {_fmt(estimate['total_median_s'])}")
    print(f"  high   {_fmt(estimate['total_high_s'])}")
    print("note: union/candidate-closure rescue time is not included until a family proves unstable")


def show_status() -> None:
    cp = load_checkpoint()
    rows = list(cp.get("steps", {}).values())
    counts: dict[str, int] = {}
    for row in rows:
        status = str(row.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1

    print("QEDCalc master-basis batch status")
    print("checkpoint:", ROOT / "output" / "three_loop_integral_family_audit" / "three_loop_master_basis_batch_checkpoint.json")
    print("raw checkpoint step status counts:", counts)

    next_family = _auto_resume_family()
    print("auto-resume family:", next_family or "none (no runnable unfinished family)")
    _show_deferred()

    running = [row for row in rows if row.get("status") == "running"]
    if running:
        print("checkpoint entries marked running:")
        for row in running:
            family = str(row.get("family") or "")
            ready = bool(family and _family_is_ready(family))
            suffix = " (family already ready; historical/stale)" if ready else ""
            print(f"  {row.get('key')}: running{suffix}")

    problem_statuses = {"fail", "soft-fail", "needs_union", "guard-stopped", "review-required"}
    problems = [row for row in rows if row.get("status") in problem_statuses]
    unresolved: list[dict] = []
    superseded: list[dict] = []
    for row in problems:
        family = str(row.get("family") or "")
        if family and _family_is_ready(family):
            superseded.append(row)
        else:
            unresolved.append(row)

    print(f"unresolved historical/error entries: {len(unresolved)}")
    for row in unresolved[-10:]:
        print(f"  {row.get('key')}: {row.get('status')} {row.get('detail','')}")

    print(f"superseded error entries from ready families: {len(superseded)}")
    for row in superseded[-10:]:
        print(f"  {row.get('key')}: {row.get('status')} {row.get('detail','')}")


def _run_family(family: str) -> int:
    spec = master_basis_api.build_family_spec(family)
    baseline = spec.baseline_seed
    print(
        f"\n##### FAMILY {family} baseline={baseline.tag} #####",
        flush=True,
    )
    steps = family_steps(family)
    queue_keys = {step.key for step in build_queue(start_family=family)}
    for step in steps:
        if step.key not in queue_keys:
            print(f"SKIP existing/pass: {step.key}", flush=True)
            continue
        code = _run_step(step)
        if code:
            print(
                f"STOP: {step.key} failed; fix API/config and rerun with "
                f"--run --start-family {family}",
                flush=True,
            )
            return code

    boundary_solver = steps[1].solver if len(steps) > 1 else steps[0].solver
    code, audit = _run_boundary_audit(family, baseline.tag, boundary_solver)
    if code or not audit.get("audit_pass"):
        print(f"STOP: boundary audit failed for {family}", flush=True)
        return code or 24

    if audit.get("union_reduction_needed"):
        print(f"{family}: seed-dependent masters detected; entering union rescue.", flush=True)
        code = _run_union_rescue(family, baseline.tag)
        if code:
            return code
        return 0

    if not audit.get("stable_under_one_axis_extensions"):
        print(
            f"STOP: {family} is neither stable nor marked for union reduction.",
            flush=True,
        )
        return 25

    count = int(audit.get("baseline_master_count", 0))
    source = str(audit.get("baseline_master_source") or "")
    if count <= 0 or not source:
        print(f"STOP: invalid stable baseline metadata for {family}", flush=True)
        return 26
    _record_promotion_ready(
        family,
        baseline.tag,
        basis_count=count,
        basis_source=source,
        proof_mode="stable-one-axis-baseline",
        proof_audit=str(_boundary_audit_path(family, baseline.tag, boundary_solver)),
    )

    return 0


def run_batch(
    start_family: str | None,
    max_families: int | None,
    *,
    resume_mode: bool = False,
) -> int:
    if resume_mode and start_family is None:
        start_family = _auto_resume_family()
        if start_family is None:
            print("Nothing runnable to resume.", flush=True)
            return 30 if _show_deferred() else 0
        print(f"AUTO RESUME: first unfinished family is {start_family}", flush=True)

    families, diagram_count = _select_families(start_family, max_families)
    if not families:
        if max_families is not None:
            print(
                f"No unfinished family remains within max-families={max_families}.",
                flush=True,
            )
        else:
            print("No runnable unfinished pending family remains.", flush=True)
        return 30 if _show_deferred() else 0

    initial_queue = _queue_for_families(families)
    initial_estimate = estimate_queue(initial_queue)
    finish = datetime.now().astimezone() + timedelta(seconds=initial_estimate["total_median_s"])
    print("QEDCalc unattended master-basis run", flush=True)
    print(
        f"selected families={len(families)} covered_diagrams={diagram_count}" +
        (f" max_families={max_families}" if max_families is not None else ""),
        flush=True,
    )
    print(f"first family={families[0]} last family={families[-1]}", flush=True)
    print(
        f"seed steps currently pending: {initial_estimate['step_count']} "
        f"median~{_fmt(initial_estimate['total_median_s'])} "
        f"range~{_fmt(initial_estimate['total_low_s'])}..{_fmt(initial_estimate['total_high_s'])}",
        flush=True,
    )
    print(
        f"seed-stage median finish~{finish.strftime('%Y-%m-%d %H:%M %Z')} "
        "(union/closure rescue time is added only when needed)",
        flush=True,
    )

    for family in families:
        if _family_is_ready(family):
            print(f"SKIP promotion-ready family: {family}", flush=True)
            continue
        try:
            code = _run_family(family)
        except VerifiedGuardStop as exc:
            reason = str(exc)
            if exc.project is not None:
                from examples.three_loop_master_basis_sector_rescue import run as rescue
                try:
                    local = rescue(family, exc.project)
                except Exception as err:
                    print("STOP FOR REVIEW: sector rescue:", str(err), flush=True)
                    return 126
                if local.get("report"):
                    reason += "; local evidence: " + local["report"]
            _change_deferral(family, reason)
            print("AUTO DEFER:", family, str(exc), flush=True)
            continue
        except VerifiedClosureMismatch as exc:
            _change_deferral(family, str(exc))
            print("AUTO DEFER CLOSURE MISMATCH:", family, str(exc), flush=True)
            continue
        except ProtectedExecutionStop as exc:
            print("STOP FOR REVIEW:", str(exc), flush=True)
            return 126
        if code:
            return code

    if _show_deferred():
        print("Selected run finished; deferred families remain unfinished.", flush=True)
        return 30
    print(
        "All scheduled families reached promotion-ready status. "
        "Review promotion-ready audits, then update the executable registry in Git.",
        flush=True,
    )
    return 0


def main() -> None:
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--status", action="store_true")
    mode.add_argument("--run", action="store_true")
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--defer", metavar="FAMILY")
    mode.add_argument("--release", metavar="FAMILY")
    p.add_argument("--reason")
    p.add_argument("--start-family")
    p.add_argument("--max-families", type=int)
    args = p.parse_args()

    _cache_registry_once()
    if args.plan:
        show_plan(args.start_family, args.max_families)
        return
    if args.status:
        show_status()
        return
    with _controller_lock():
        if args.defer:
            _change_deferral(args.defer, args.reason or "")
            return
        if args.release:
            _change_deferral(args.release, None)
            return
        raise SystemExit(run_batch(args.start_family, args.max_families, resume_mode=bool(args.resume)))


if __name__ == "__main__":
    main()
