"""Generic final candidate-closure audit for stage-2 three-loop master bases.

After a seed-dependent family has been reduced through a common mandatory-union
context, this helper takes the resulting candidate master basis and proves it at
the three one-axis extensions of the common r/s/d envelope.  The initial
candidate closure preserves the full union target context.  Once a strict-subset
candidate refinement has already been proven, later stability checks use only
the refined candidate masters as mandatory targets; the original union reduction
remains the proof that the full target set reduces into that candidate basis.

The companion BAT file launches Kira/FireFly.  This module only prepares the
projects and audits completed reductions.
"""
from __future__ import annotations

import argparse
import json
import os
import hashlib
from pathlib import Path
import re
from typing import Iterable

from three_loop.integral_family_classification import ROOT
from three_loop.master_basis_api import (
    Seed,
    build_family_spec,
    export_kira_project,
    find_single_masters_final,
    find_or_infer_masters,
    find_master_list,
    parse_integral,
)

AUDIT_DIR = ROOT / "output" / "three_loop_integral_family_audit"
MANDATORY_NAME = "mandatory_candidate_closure_targets.txt"


def _parse_seed(text: str) -> Seed:
    m = re.fullmatch(r"r(\d+)s(\d+)d(\d+)", text.strip())
    if not m:
        raise argparse.ArgumentTypeError("seed must look like r8s3d0")
    return Seed(*(int(x) for x in m.groups()))


def _normalize_integral(text: str, family_id: str) -> str:
    family, indices = parse_integral(text)
    if family != family_id:
        raise ValueError(f"integral belongs to {family!r}, expected {family_id!r}: {text}")
    if len(indices) != 12:
        raise ValueError(f"expected 12 indices: {text}")
    return f"{family}[{','.join(str(x) for x in indices)}]"


def _read_integrals(path: Path, family_id: str) -> list[str]:
    if not path.exists():
        raise FileNotFoundError(path)
    out: list[str] = []
    seen: set[str] = set()
    pattern = re.compile(rf"{re.escape(family_id)}\s*\[[^\]]+\]")
    text = path.read_text(encoding="utf-8", errors="replace")
    for raw in pattern.findall(text):
        item = _normalize_integral(re.sub(r"\s+", "", raw), family_id)
        if item not in seen:
            seen.add(item)
            out.append(item)
    if not out:
        raise ValueError(f"no {family_id} integrals found in {path}")
    return out


def _target_sectors(targets: list[str]) -> list[int]:
    sectors: set[int] = set()
    for target in targets:
        _, indices = parse_integral(target)
        sector = sum(1 << i for i, power in enumerate(indices) if int(power) > 0)
        sectors.add(sector)
    return sorted(sectors)


def _maximal_sectors(sectors: list[int]) -> list[int]:
    unique = sorted(set(int(x) for x in sectors))
    return [
        sector for sector in unique
        if not any(sector != other and (sector & other) == sector for other in unique)
    ]


def _union_audit(family_id: str, solver: str, baseline_seed: Seed) -> tuple[Path, dict]:
    pattern = (
        f"three_loop_{family_id.lower()}_{solver}_{baseline_seed.tag}_"
        "union_*_reduction_audit.json"
    )
    hits = sorted(AUDIT_DIR.glob(pattern))
    passing: list[tuple[Path, dict]] = []
    for path in hits:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("audit_pass"):
            passing.append((path, data))
    if not passing:
        raise FileNotFoundError(
            f"no passing union/refinement audit for {family_id} {baseline_seed.tag}; "
            f"hits={hits}"
        )
    # Candidate refinement may produce a newer, stricter basis than the initial
    # union reduction. Prefer the newest passing artifact.
    path, data = max(passing, key=lambda item: item[0].stat().st_mtime)
    return path, data


def _resolve(args: argparse.Namespace):
    spec = build_family_spec(args.family)
    baseline_seed = args.baseline_seed or spec.baseline_seed
    audit_path, audit = _union_audit(spec.family_id, args.solver, baseline_seed)
    envelope = _parse_seed(str(audit["required_envelope"]))
    source_targets = Path(str(audit["source_target_file"]))
    candidate_file = Path(str(audit["candidate_master_copy"]))
    union_targets = _read_integrals(source_targets, spec.family_id)
    candidate = _read_integrals(candidate_file, spec.family_id)

    audit_stage = str(audit.get("stage") or "")
    refined_candidate_only = audit_stage == "master_basis_candidate_refinement"

    closure: list[str] = []
    seen: set[str] = set()
    closure_source = candidate if refined_candidate_only else [*union_targets, *candidate]
    for item in closure_source:
        if item not in seen:
            seen.add(item)
            closure.append(item)

    closure_mode = (
        "refined-candidate-only"
        if refined_candidate_only
        else "union-plus-candidate"
    )
    return (
        spec,
        baseline_seed,
        audit_path,
        envelope,
        source_targets,
        union_targets,
        candidate_file,
        candidate,
        closure,
        closure_mode,
    )


def _reusable_masters_project(
    project: Path,
    family_id: str,
    closure_targets: list[str],
) -> tuple[bool, str]:
    """Return whether an initiate-only boundary result can be reused safely.

    Kira may discover and write the masters list before finishing the later
    mandatory equation-selection pass.  For solver=masters, closure auditing
    only needs that master set.  Reuse it only when the exact mandatory target
    copy still matches the current closure target set.
    """
    mandatory = project / MANDATORY_NAME
    if not mandatory.exists():
        return False, "mandatory target copy missing"
    try:
        prepared = _read_integrals(mandatory, family_id)
    except Exception as exc:
        return False, f"cannot read mandatory target copy: {exc}"
    if prepared != closure_targets:
        return False, "mandatory target copy differs from current closure targets"
    try:
        path, masters = find_master_list(project, family_id)
    except Exception as exc:
        return False, f"master list unavailable: {exc}"
    if not masters:
        return False, "master list is empty"
    return True, f"{len(masters)} masters from {path}"


def _stem(family_id: str, solver: str, baseline_seed: Seed, envelope: Seed) -> str:
    return (
        f"three_loop_{family_id.lower()}_{solver}_{baseline_seed.tag}_"
        f"candidate_{envelope.tag}_closure"
    )


def _project(family_id: str, solver: str, baseline_seed: Seed, seed: Seed) -> Path:
    return ROOT / "output" / (
        f"kira_{family_id.lower()}_{solver}_candidate_closure_"
        f"{baseline_seed.tag}_{seed.tag}"
    )


def _manifest_path(family_id: str, solver: str, baseline_seed: Seed, envelope: Seed) -> Path:
    return AUDIT_DIR / f"{_stem(family_id, solver, baseline_seed, envelope)}_manifest.json"


def prepare(args: argparse.Namespace) -> None:
    (
        spec,
        baseline_seed,
        union_audit_path,
        envelope,
        source_targets,
        union_targets,
        candidate_file,
        candidate,
        closure,
        closure_mode,
    ) = _resolve(args)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    projects: list[dict[str, str]] = []
    reduce_sectors = _target_sectors(closure)
    if closure_mode == "refined-candidate-only":
        # At refinement stage the full union reduction has already established
        # that every original union target reduces into the candidate basis.
        # The remaining task is only to test whether those candidate masters
        # stay masters at stronger one-axis envelopes.  Restrict Kira's family
        # top-level sectors to the maximal sectors that actually contain the
        # refined candidates instead of forcing the original full top sector.
        top_level_sectors = _maximal_sectors(reduce_sectors)
        top_level_mode = "refined-candidate-maximal-sectors"
    else:
        top_level_sectors = _maximal_sectors([spec.top_sector, *reduce_sectors])
        top_level_mode = "full-family-top-sector"
    for seed in envelope.one_axis_extensions():
        project = _project(spec.family_id, args.solver, baseline_seed, seed)
        reusable = False
        reuse_note = ""
        if args.solver == "masters" and project.exists():
            reusable, reuse_note = _reusable_masters_project(
                project, spec.family_id, closure
            )
        if not reusable:
            export_kira_project(
                spec,
                project,
                seed=seed,
                solver=args.solver,
                mandatory_file=MANDATORY_NAME,
                reduce_sectors=reduce_sectors,
                top_level_sectors=top_level_sectors,
                clean=True,
            )
            mandatory = project / MANDATORY_NAME
            mandatory.write_text("\n".join(closure) + "\n", encoding="utf-8", newline="\n")
        else:
            mandatory = project / MANDATORY_NAME
            print(
                f"REUSE MASTER RESULT {seed.tag}: {reuse_note}",
                flush=True,
            )
        projects.append({
            "seed": seed.tag,
            "project": str(project),
            "mandatory_file": str(mandatory),
            "reused_master_result": reusable,
            "reuse_note": reuse_note,
        })

    manifest = {
        "schema_version": 1,
        "stage": "master_basis_candidate_closure",
        "family": spec.family_id,
        "representative": spec.representative,
        "diagrams": list(spec.diagrams),
        "baseline_seed": baseline_seed.tag,
        "solver": args.solver,
        "union_reduction_audit": str(union_audit_path),
        "source_union_target_file": str(source_targets),
        "union_target_count": len(union_targets),
        "candidate_envelope": envelope.tag,
        "candidate_master_file": str(candidate_file),
        "candidate_master_count": len(candidate),
        "candidate_masters": candidate,
        "closure_mode": closure_mode,
        "closure_target_count": len(closure),
        "closure_targets": closure,
        "reduce_sectors": reduce_sectors,
        "top_level_mode": top_level_mode,
        "top_level_sectors": top_level_sectors,
        "boundaries": projects,
    }
    manifest_path = _manifest_path(spec.family_id, args.solver, baseline_seed, envelope)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n"
    )

    print("QEDCalc generic candidate master closure prepare")
    print(f"family: {spec.family_id}")
    print(f"diagrams: {list(spec.diagrams)}")
    print(f"baseline seed: {baseline_seed.tag}")
    print(f"solver: {args.solver}")
    print(f"candidate envelope: {envelope.tag}")
    print(f"union targets: {len(union_targets)}")
    print(f"candidate masters: {len(candidate)}")
    print(f"closure mode: {closure_mode}")
    print(f"closure targets: {len(closure)}")
    print(f"mandatory target sectors: {reduce_sectors}")
    print(f"top-level mode: {top_level_mode}")
    print(f"Kira top-level sectors: {top_level_sectors}")
    for row in projects:
        print(f"boundary {row['seed']}: {row['project']}")
    print(f"manifest: {manifest_path}")
    print("QEDCalc generic candidate master closure prepare PASS")


def print_projects(args: argparse.Namespace) -> None:
    (
        spec, baseline_seed, _, envelope, _, _, _, _, closure, _
    ) = _resolve(args)
    for seed in envelope.one_axis_extensions():
        project = _project(spec.family_id, args.solver, baseline_seed, seed)
        if args.solver == "masters":
            reusable, _ = _reusable_masters_project(
                project, spec.family_id, closure
            )
            if reusable:
                continue
        print(str(project))


def check_project(args: argparse.Namespace) -> None:
    (
        spec, baseline_seed, _, _, _, _, _, _, closure, _
    ) = _resolve(args)
    project = Path(args.check_project)
    reusable, note = _reusable_masters_project(
        project, spec.family_id, closure
    )
    if reusable:
        print(f"REUSABLE MASTER RESULT: {project}: {note}")
        return
    print(f"NOT REUSABLE: {project}: {note}")
    raise SystemExit(1)


def _reduction_files(project: Path, family_id: str) -> list[Path]:
    result_root = project / "results" / family_id
    if not result_root.exists():
        return []
    preferred = [result_root / "kira_integrals.kira"]
    hits = [p for p in preferred if p.exists()]
    for pattern in ("*.kira", "*.txt", "*.m"):
        for path in result_root.rglob(pattern):
            if path.name == "masters.final" or path in hits:
                continue
            hits.append(path)
    return hits


def _equation_lhs(text: str, family_id: str) -> dict[str, str]:
    """Best-effort parser for Kira text exports.

    Kira versions differ slightly in whitespace and line wrapping.  We only need
    a conservative answer: an explicit LHS proves that a non-master target was
    reduced (or zero); absence leaves it unresolved rather than guessing.
    """
    integral = rf"{re.escape(family_id)}\s*\[[^\]]+\]"
    eq = re.compile(rf"(?ms)^\s*({integral})\s*=\s*(.*?)(?=^\s*{integral}\s*=|\Z)")
    out: dict[str, str] = {}
    for match in eq.finditer(text):
        lhs = _normalize_integral(re.sub(r"\s+", "", match.group(1)), family_id)
        out[lhs] = match.group(2).strip()
    return out


def _classify_targets(project: Path, family_id: str, targets: Iterable[str], masters: list[str]) -> dict:
    master_set = set(masters)
    equations: dict[str, str] = {}
    files = _reduction_files(project, family_id)
    for path in files:
        try:
            equations.update(_equation_lhs(path.read_text(encoding="utf-8", errors="replace"), family_id))
        except OSError:
            pass

    buckets = {"master": [], "reduced": [], "zero": [], "unresolved": []}
    family_pattern = re.compile(rf"{re.escape(family_id)}\s*\[")
    for target in targets:
        if target in master_set:
            buckets["master"].append(target)
            continue
        rhs = equations.get(target)
        if rhs is None:
            buckets["unresolved"].append(target)
        elif family_pattern.search(rhs):
            buckets["reduced"].append(target)
        else:
            # A completed Kira equation without a family integral on the RHS is
            # a zero/scaleless result for this reduction purpose.
            buckets["zero"].append(target)
    return {
        "counts": {key: len(value) for key, value in buckets.items()},
        "items": buckets,
        "reduction_files": [str(p) for p in files],
    }


def finalize(args: argparse.Namespace) -> None:
    (
        spec,
        baseline_seed,
        union_audit_path,
        envelope,
        source_targets,
        union_targets,
        candidate_file,
        candidate,
        closure,
        closure_mode,
    ) = _resolve(args)
    manifest_path = _manifest_path(spec.family_id, args.solver, baseline_seed, envelope)
    if not manifest_path.exists():
        raise FileNotFoundError(f"closure manifest not found; run --prepare first: {manifest_path}")

    rows: list[dict] = []
    errors: list[str] = []
    candidate_set = set(candidate)
    for seed in envelope.one_axis_extensions():
        project = _project(spec.family_id, args.solver, baseline_seed, seed)
        try:
            masters_path, masters, master_source_mode = find_or_infer_masters(
                project,
                spec.family_id,
                mandatory_targets=closure,
            )
        except Exception as exc:
            errors.append(f"{seed.tag}: {exc}")
            rows.append({"seed": seed.tag, "project": str(project), "stable": False, "error": str(exc)})
            continue

        current_set = set(masters)
        missing_candidate_masters = sorted(candidate_set - current_set)
        new_masters = sorted(current_set - candidate_set)

        if args.solver == "masters":
            # Initiate-only mode intentionally has no reduction equations.
            # Because every boundary uses the exact same mandatory closure
            # target set, compare the discovered master sets directly.
            # Equality proves stability at that boundary; a strict subset is a
            # valid refinement signal; masters outside the candidate mean the
            # candidate is not stable in the stronger context.
            candidate_status = {
                "mode": "initiate-only-set-comparison",
                "candidate_count": len(candidate_set),
                "boundary_master_count": len(current_set),
                "retained_candidate": len(candidate_set & current_set),
                "missing_candidate": missing_candidate_masters,
                "new_masters": new_masters,
            }
            union_status = {"mode": "not-applicable-without-reduction-equations"}
            closure_status = {"mode": "not-applicable-without-reduction-equations"}
            stable = current_set == candidate_set
            refinement_candidate = bool(current_set) and current_set < candidate_set
            if not stable:
                errors.append(
                    f"{seed.tag}: initiate-only candidate set changed; "
                    f"missing={len(missing_candidate_masters)}, new={len(new_masters)}, "
                    f"refinement_candidate={refinement_candidate}"
                )
        else:
            candidate_status = _classify_targets(project, spec.family_id, candidate, masters)
            union_status = _classify_targets(project, spec.family_id, union_targets, masters)
            closure_status = _classify_targets(project, spec.family_id, closure, masters)
            candidate_unresolved = candidate_status["counts"]["unresolved"]
            closure_unresolved = closure_status["counts"]["unresolved"]
            stable = not missing_candidate_masters and candidate_unresolved == 0 and closure_unresolved == 0
            refinement_candidate = False
            if not stable:
                errors.append(
                    f"{seed.tag}: candidate/closure unstable; missing candidate masters="
                    f"{len(missing_candidate_masters)}, unresolved={closure_unresolved}"
                )

        rows.append({
            "seed": seed.tag,
            "project": str(project),
            "masters_final": str(masters_path),
            "master_source_mode": master_source_mode,
            "master_count": len(masters),
            "candidate_status": candidate_status,
            "union_target_status": union_status,
            "closure_target_status": closure_status,
            "missing_candidate_masters": missing_candidate_masters,
            "new_masters": new_masters,
            "refinement_candidate": refinement_candidate,
            "stable": stable,
        })

    stable_all = not errors and len(rows) == 3 and all(row.get("stable") for row in rows)
    stem = _stem(spec.family_id, args.solver, baseline_seed, envelope)
    audit_json = AUDIT_DIR / f"{stem}_audit.json"
    audit_txt = AUDIT_DIR / f"{stem}_audit.txt"
    audit = {
        "schema_version": 1,
        "family": spec.family_id,
        "representative": spec.representative,
        "diagrams": list(spec.diagrams),
        "baseline_seed": baseline_seed.tag,
        "solver": args.solver,
        "union_reduction_audit": str(union_audit_path),
        "source_union_target_file": str(source_targets),
        "union_target_count": len(union_targets),
        "candidate_envelope": envelope.tag,
        "candidate_master_file": str(candidate_file),
        "candidate_master_count": len(candidate),
        "closure_mode": closure_mode,
        "closure_target_count": len(closure),
        "boundary_rows": rows,
        "stable_under_one_axis_extensions": stable_all,
        "errors": errors,
        "audit_pass": stable_all,
    }
    audit_json.write_text(
        json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n"
    )

    lines = [
        "QEDCalc generic candidate master closure aggregate audit",
        f"family: {spec.family_id}",
        f"diagrams: {list(spec.diagrams)}",
        f"baseline seed: {baseline_seed.tag}",
        f"solver: {args.solver}",
        f"candidate envelope: {envelope.tag}",
        f"union targets: {len(union_targets)}",
        f"candidate masters: {len(candidate)}",
        f"closure targets: {len(closure)}",
    ]
    for row in rows:
        if "error" in row:
            lines.append(f"{row['seed']}: ERROR {row['error']}")
            continue
        if args.solver == "masters":
            cs = row["candidate_status"]
            lines.extend([
                f"{row['seed']}: masters={row['master_count']} stable={row['stable']}",
                f"  retained candidate: {cs['retained_candidate']}/{cs['candidate_count']}",
                f"  missing candidate masters: {len(row['missing_candidate_masters'])}",
                f"  new masters: {len(row['new_masters'])}",
                f"  refinement candidate: {row['refinement_candidate']}",
            ])
        else:
            cc = row["candidate_status"]["counts"]
            uc = row["union_target_status"]["counts"]
            lines.extend([
                f"{row['seed']}: masters.final={row['master_count']} stable={row['stable']}",
                f"  candidate status: {cc}",
                f"  union target status: {uc}",
                f"  missing candidate masters: {len(row['missing_candidate_masters'])}",
            ])
    lines.extend([
        f"stable under tested one-axis extensions: {stable_all}",
        f"internal audit errors: {len(errors)}",
        f"audit JSON: {audit_json}",
        f"audit TXT: {audit_txt}",
        "QEDCalc generic candidate master closure aggregate audit " + ("PASS" if stable_all else "FAIL"),
    ])
    audit_txt.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    for line in lines:
        print(line)
    if not stable_all:
        for item in errors:
            print("ERROR:", item)
        # Only a completed, current strict-subset audit may return refinement
        # control to the guarded controller. Other errors remain failures.
        if (args.solver == "masters" and len(rows) == 3
                and all("error" not in row and not row.get("new_masters")
                        and (row.get("stable") or row.get("refinement_candidate"))
                        for row in rows)
                and any(row.get("refinement_candidate") for row in rows)):
            token = os.environ.get("QEDCALC_GUARD_TOKEN")
            event = os.environ.get("QEDCALC_GUARD_EVENT")
            if token and event:
                with Path(event).open("x", encoding="utf-8") as out:
                    json.dump({"token": token, "kind": "closure_refinement",
                               "audit": str(audit_json),
                               "sha256": hashlib.sha256(audit_json.read_bytes()).hexdigest()}, out)
                    out.flush()
                    os.fsync(out.fileno())
                raise SystemExit(31)
        # A completed mathematical mismatch is not a solver or resource failure.
        # Emit a distinct authenticated event only for real, successful masters runs.
        if args.solver == "masters" and len(rows) == 3 and any(row.get("new_masters") for row in rows):
            valid = True
            for row in rows:
                if "error" in row or not row.get("master_count") or row.get("master_source_mode") is None:
                    valid = False
                    break
                receipt = Path(row["project"]) / "standard_guard_exit.json"
                if not receipt.is_file():
                    valid = False
                    break
                result = json.loads(receipt.read_text(encoding="utf-8"))
                if result.get("success") is not True or result.get("reason") != "kira_exit" or result.get("kira_returncode") != 0:
                    valid = False
                    break
            token = os.environ.get("QEDCALC_GUARD_TOKEN")
            event = os.environ.get("QEDCALC_GUARD_EVENT")
            if valid and token and event:
                with Path(event).open("x", encoding="utf-8") as out:
                    json.dump({"token": token, "kind": "closure_new_masters",
                               "audit": str(audit_json),
                               "sha256": hashlib.sha256(audit_json.read_bytes()).hexdigest()}, out)
                    out.flush()
                    os.fsync(out.fileno())
                raise SystemExit(32)
        raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--family", required=True)
    parser.add_argument("--baseline-seed", type=_parse_seed)
    parser.add_argument("--solver", choices=("ordinary", "firefly", "masters"), default="firefly")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare", action="store_true")
    group.add_argument("--finalize", action="store_true")
    group.add_argument("--print-projects", action="store_true")
    group.add_argument("--check-project", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args)
    elif args.finalize:
        finalize(args)
    elif args.check_project is not None:
        check_project(args)
    else:
        print_projects(args)


if __name__ == "__main__":
    main()
