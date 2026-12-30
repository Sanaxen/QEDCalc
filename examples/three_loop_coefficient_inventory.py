"""Read-only first-pass inventory for the 72-diagram coefficient phase.

Only the new report directory is written. File presence is not reduction
coverage, and historical PASS metadata is not a new exact-coefficient proof.
No solver, trace, expression evaluation, or database query is performed.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = "data/three_loop_master_basis_catalog.json"
DEFINITIONS = "data/three_loop_master_basis_definitions.json"
INPUT_MANIFEST = "input/three_loop/manifest.json"
TOPOLOGIES = "data/three_loop_topologies.json"
CATALOGUE_SHA = "00f78b6a9dda66c01e3299d246a8b0bff8d069a110242e8f2a561ed96cd82a99"
DEFINITIONS_SHA = "44856f998e182076dad37e23354c616f2e324afab1d6e2db85622889b364c640"
EXPECTED_IDS = (
    [f"Q{i:02}" for i in range(1, 51)]
    + [f"VP{i:02}" for i in range(1, 13)]
    + ["VP4A", "VP4B", "VP4C", "VP22"]
    + [f"LBL{i:02}" for i in range(1, 7)]
)
Q01_PROJECT = "output/kira_q01_full_demand_r9s3d0"
Q01_RESULT = Q01_PROJECT + "/exact944_r9s3d1_firefly/results/Q01_full"
Q01_TARGET = "q01_exact944_r9s3d1_firefly_boundary_targets"
MAX_READ = 128 * 1024 * 1024
INDEX_BODY = r"\s*(?:[-+]?\d+\s*,\s*){11}[-+]?\d+\s*"
NATIVE_RE = re.compile(r"I\((" + INDEX_BODY + r")\)")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(path):
    require(path.stat().st_size <= MAX_READ, f"inventory read limit: {path}")
    with path.open("rb") as stream:
        data = stream.read(MAX_READ + 1)
    require(len(data) <= MAX_READ, f"inventory read limit: {path}")
    return data


def read_json(path):
    return json.loads(read_bytes(path).decode("utf-8-sig"))


def path_record(root, path):
    record = {"path": path.relative_to(root).as_posix(), "exists": False, "size_bytes": None}
    if path.is_file():
        record.update(exists=True, size_bytes=path.stat().st_size)
    return record


def pinned_record(root, path):
    record = path_record(root, path)
    if record["exists"]:
        if record["size_bytes"] <= MAX_READ:
            try:
                record["sha256"] = sha(read_bytes(path))
            except (OSError, ValueError) as exc:
                record["sha256"] = None
                record["hash_status"] = "REVIEW_REQUIRED"
                record["hash_error"] = str(exc)
        else:
            record["sha256"] = None
            record["hash_status"] = "DEFERRED_SIZE_LIMIT"
    return record


def tuple12(values):
    require(isinstance(values, (list, tuple)) and len(values) == 12
            and all(type(x) is int for x in values), "invalid 12-index tuple")
    return tuple(values)


def parse_key(text, family):
    match = re.fullmatch(re.escape(family) + r"\[(" + INDEX_BODY + r")\]", text.strip())
    require(match is not None, f"invalid {family} integral key: {text[:100]}")
    return tuple12([int(x.strip()) for x in match.group(1).split(",")])


def definition_fingerprint(family, definitions):
    # Same serialization as registered_basis_definition.fingerprint.
    payload = {k: v for k, v in definitions.items() if k != "families"}
    payload.update(family_id=family, definition=definitions["families"][family])
    return sha(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def load_scope(root):
    cb, db = (read_bytes(root / p) for p in (CATALOGUE, DEFINITIONS))
    require(sha(cb) == CATALOGUE_SHA and sha(db) == DEFINITIONS_SHA,
            "registered catalogue/definition hash mismatch")
    catalogue, definitions = json.loads(cb), json.loads(db)
    require(definitions["catalogue_sha256"] == CATALOGUE_SHA, "definition binding mismatch")
    families, diagrams = {}, {}
    for c in catalogue["families"]:
        f = c["family"]
        require(f not in families, f"duplicate family: {f}")
        d = definitions["families"][f]
        keys = [parse_key(x, f) for x in c["masters"]]
        require(len(keys) == len(set(keys)) == c["master_count"]
                and c["basis_id"] == d["basis_id"]
                and c["normalized_set_sha256"] == d["normalized_set_sha256"]
                and len(d["propagators"]) == 12, f"{f}: basis/definition mismatch")
        families[f] = {"family": f, "basis_id": c["basis_id"],
                       "master_count": len(keys), "diagram_ids": c["diagram_ids"],
                       "definition_sha256": definition_fingerprint(f, definitions),
                       "registered_master_source": c["master_source"]}
        for g in c["diagram_ids"]:
            require(g not in diagrams, f"duplicate diagram: {g}")
            diagrams[g] = families[f]
    require(set(families) == set(definitions["families"]) and len(families) == 45
            and set(diagrams) == set(EXPECTED_IDS)
            and sum(f["master_count"] for f in families.values()) == 3849
            and sum(f["master_count"] for f in diagrams.values()) == 5999,
            "registered scope mismatch")
    manifest = read_json(root / INPUT_MANIFEST)
    require([x["diagram_id"] for x in manifest["files"]] == EXPECTED_IDS,
            "formal input manifest scope mismatch")
    return families, diagrams, definitions, catalogue, manifest


def check_input(root, row, topology):
    g = row["diagram_id"]
    expected = f"input/three_loop/{g}.tex"
    require(row["path"] == expected, f"{g}: manifest path mismatch")
    rec = path_record(root, root / expected)
    try:
        # The original input pipeline hashes text with universal newlines.
        data = read_bytes(root / expected).decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        digest = sha(data.encode("utf-8"))
        meta = [json.loads(line[len("% qedcalc_meta: "):]) for line in data.splitlines()
                if line.startswith("% qedcalc_meta: ")]
        require(digest == row["sha256"] and len(meta) == 1
                and meta[0]["diagram_id"] == g
                and meta[0]["physical_family"] == row["physical_family"]
                and meta[0]["graph"] == topology, "input hash/graph identity mismatch")
        rec.update(status="MATCH", sha256=digest)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        rec.update(status="REVIEW_REQUIRED", error=str(exc))
    return rec


def diagram_sources(root, diagram_id, fingerprint):
    base = root / "output" / f"3loop_{diagram_id.lower()}"
    paths = {suffix: Path(str(base) + "_" + suffix) for suffix in (
        "projected_scalar.txt", "projected_scalar_summary.json",
        "projected_scalar_pq.txt", "projected_scalar_pq.meta.json",
        "integral_indices.txt", "integral_indices.meta.json")}
    sources = {k: path_record(root, p) for k, p in paths.items()}
    sidecar_status = "NOT_PRESENT"
    sidecar = paths["integral_indices.meta.json"]
    if sidecar.is_file():
        try:
            record = read_json(sidecar)
            # Native-basis fingerprints from older Q code are not registered
            # ordered-definition fingerprints, so do not equate them.
            observed = record.get("registered_definition_sha256")
            sidecar_status = ("REGISTERED_FINGERPRINT_REPORTED" if observed == fingerprint
                              else "REGISTERED_FINGERPRINT_MISMATCH" if observed
                              else "NATIVE_OR_UNDECLARED_COORDINATES")
        except (OSError, ValueError, AttributeError):
            sidecar_status = "UNREADABLE"
    projected = any(sources[k]["exists"] and sources[k]["size_bytes"] > 0 for k in
                    ("projected_scalar.txt", "projected_scalar_pq.txt"))
    index = sources["integral_indices.txt"]
    has_indices = index["exists"] and index["size_bytes"] > 0
    return {"sources": sources, "projected_artifact_present": projected,
            "native_index_artifact_present": has_indices,
            "coordinate_sidecar_status": sidecar_status,
            "canonical_target_count_verified": None,
            "verified_reduction_target_count": None,
            "new_reduction_target_count": None,
            "state": "INDEX_ARTIFACT_REVIEW" if has_indices else
                     "PROJECTED_ARTIFACT_REVIEW" if projected else "INPUT_ONLY_AT_EXPECTED_PATHS"}


def discover_projects(root, families):
    """Inspect output/kira_* and nested projects to depth 3; never scan DBs."""
    output = root / "output"
    rows = {f: [] for f in families}
    if not output.is_dir():
        return rows
    skip = {"results", "config", "sectormappings", "equations", "tmp", "log", "logs",
            "input", "systems", "checkpoints", "database", "__pycache__"}
    def visit(project, depth):
        results = project / "results"
        if results.is_dir() and not results.is_symlink():
            for f in families:
                result = results / f
                if not result.is_dir() or result.is_symlink():
                    continue
                entries = sorted(p for p in result.iterdir() if p.is_file() and not p.is_symlink())
                exports = [p for p in entries if p.suffix.lower() == ".inc"]
                table = result / "kira"
                id2int = result / "id2int"
                files = [p for p in entries if p.name in ("masters", "master", "masters.final", "kira", "id2int", "kira.db")]
                files += exports
                cfg = project / "config" / "integralfamilies.yaml"
                kin = project / "config" / "kinematics.yaml"
                rows[f].append({
                    "project": project.relative_to(root).as_posix(),
                    "result_dir": result.relative_to(root).as_posix(),
                    "files": [path_record(root, p) for p in files],
                    "definition_config": path_record(root, cfg),
                    "kinematics_config": path_record(root, kin),
                    "job": path_record(root, project / "jobs.yaml"),
                    "manifest": path_record(root, project / "qedcalc_master_basis_manifest.json"),
                    "form_export_present": bool(exports),
                    "table_and_id2int_present": table.is_file() and id2int.is_file(),
                    "candidate_kind": "FORM_EXPORT_PRESENT_UNVERIFIED" if exports else
                        "TABLE_AND_ID2INT_PRESENT_UNVERIFIED" if table.is_file() and id2int.is_file()
                        else "NO_EXPLICIT_REDUCTION_EXPORT_FOUND",
                })
        if depth < 3:
            for child in sorted(project.iterdir()):
                if child.is_dir() and not child.is_symlink() and child.name.lower() not in skip:
                    visit(child, depth + 1)
    for project in sorted(output.glob("kira_*")):
        if project.is_dir() and not project.is_symlink():
            visit(project, 0)
    return rows


def discover_reports(root, families):
    """Find candidate historical report names in known shallow locations."""
    out = root / "output"
    rows = {f: [] for f in families}
    tokens = {f: re.compile(r"(?:^|_)" + re.escape(f.removesuffix("_full").lower()) + r"(?:_|\.|$)")
              for f in families}
    # No recursive walk of large historical proof/solver trees.
    for directory in (out, out / "three_loop_integral_family_audit",
                      out / "three_loop_stage5", root):
        if not directory.is_dir():
            continue
        for p in sorted(directory.iterdir()):
            if p.is_file() and not p.is_symlink() and p.suffix.lower() == ".json":
                for f, pattern in tokens.items():
                    if pattern.search(p.name.lower()):
                        rows[f].append(path_record(root, p))
    return rows


def key_file(path, family, *, allow_kira_comment=False):
    data = read_bytes(path).decode("utf-8-sig")
    rows = []
    for line in data.splitlines():
        if not line.strip():
            continue
        if allow_kira_comment:
            # Kira masters/masters.final append the sector ID after #.
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
        rows.append(parse_key(line, family))
    require(len(rows) == len(set(rows)), f"{path.name}: duplicate keys")
    return set(rows)


def valid_q01_alt_job(path):
    # Compare the historical generator contract, not an arbitrary parent's
    # configuration. Universal newline normalization handles Windows files.
    expected = f"""jobs:
  - reduce_sectors:
      reduce:
        - {{topologies: [Q01_full], sectors: [511], r: 9, s: 3, d: 1}}
      select_integrals:
        select_mandatory_list:
          - [Q01_full,{Q01_TARGET}]
      run_symmetries: true
      run_initiate: true
      run_triangular: false
      run_back_substitution: false
      run_firefly: true
      alt_dir: exact944_r9s3d1_firefly
  - kira2form:
      target:
        - [Q01_full,{Q01_TARGET}]
      alt_dir: exact944_r9s3d1_firefly
"""
    return path.read_text(encoding="utf-8-sig") == expected


def audit_form_graph(path, family, masters, targets):
    """Check actual saved FORM dependency closure, not rational equality."""
    from three_loop.kira_form_parser import iter_kira_form_rules
    rules = {}
    zeros = set()
    master_rule_count = 0
    for rule in iter_kira_form_rules(path, family=family):
        lhs = tuple12(rule.lhs.indices)
        require(lhs not in rules and lhs not in zeros, "duplicate FORM rule")
        if rule.is_zero:
            require(lhs not in masters, "registered master exported as zero")
            zeros.add(lhs)
        elif rule.terms:
            children = tuple(tuple12(term.integral.indices) for term in rule.terms)
            if lhs in masters:
                # A master must not have an alternative dependency.
                require(children == (lhs,), "registered master has nonidentity dependency")
                coefficient = "".join(rule.terms[0].coefficient_form.split())
                require(coefficient in ("1", "+1", "(1)", "+(1)", "1*(1)", "+1*(1)",
                                        "num(1)*den(1)", "+num(1)*den(1)"),
                        "registered master identity coefficient requires review")
                master_rule_count += 1
            rules[lhs] = children
        else:
            raise ValueError("invalid FORM rule without integral or zero")
    require(rules or zeros, "no FORM rules found")
    memo, active, missing = {}, set(), set()
    def resolve(key):
        if key in masters or key in zeros:
            return True
        if key in memo:
            return memo[key]
        if key in active:
            raise ValueError("cycle in FORM reduction graph")
        if key not in rules:
            missing.add(key)
            return False
        active.add(key)
        outcomes = [resolve(child) for child in rules[key]]
        active.remove(key)
        memo[key] = all(outcomes)
        return memo[key]
    unresolved = [key for key in sorted(targets) if not resolve(key)]
    return {"target_count": len(targets), "master_count": len(masters),
            "rule_count": len(rules), "zero_rule_count": len(zeros),
            "master_identity_rules": master_rule_count,
            "resolved_target_count": len(targets) - len(unresolved),
            "unresolved_targets": [list(x) for x in unresolved],
            "missing_dependencies": [list(x) for x in sorted(missing)],
            "closure": not unresolved, "exact_coefficients_replayed": False}


def q01_inventory(root, catalogue, definitions):
    f = "Q01_full"
    masters = {parse_key(x, f) for c in catalogue["families"] if c["family"] == f for x in c["masters"]}
    project = root / Q01_PROJECT
    result = root / Q01_RESULT
    paths = {
        "native": root / "output/3loop_q01_integral_indices.txt",
        "targets944": project / "q01_944_targets",
        "mandatory971": project / Q01_TARGET,
        "coefficient_json": project / "q01_projected_amplitude_final60_coefficients.json",
        "coefficient_txt": project / "q01_projected_amplitude_final60_coefficients.txt",
        "api_validation": project / "q01_master_coefficient_api_validation.json",
        "masters_final": result / "masters.final",
        "raw_masters": result / "masters",
        "config": result.parent.parent / "config/integralfamilies.yaml",
        "kinematics": result.parent.parent / "config/kinematics.yaml",
        "form": result / f"kira_{Q01_TARGET}.inc",
    }
    # Kira alt_dir redirects runtime outputs, not the parent project config.
    # Only fall back when BOTH child config files are absent and the exact
    # historical generated job ties the parent, target and alt_dir together.
    paths["boundary_job"] = project / "jobs_q01_exact944_r9s3d1_firefly_boundary.yaml"
    config_origin = "ALT_PROJECT"
    if not paths["config"].exists() and not paths["kinematics"].exists():
        job = paths["boundary_job"]
        if job.is_file() and valid_q01_alt_job(job):
            paths["config"] = project / "config/integralfamilies.yaml"
            paths["kinematics"] = project / "config/kinematics.yaml"
            config_origin = "PARENT_PROJECT_VALIDATED_ALT_DIR_JOB"
        else:
            config_origin = "ALT_DIR_BINDING_NOT_VERIFIED"
    records = {k: pinned_record(root, p) for k, p in paths.items() if k != "form"}
    # FORM may be enormous; discover exact preferred file and alternatives
    # without reading or selecting a fallback by modification time.
    records["form"] = path_record(root, paths["form"])
    form_candidates = [path_record(root, p) for p in sorted(result.glob("*.inc")) if p.is_file()]
    checks, errors, missing = {}, [], []
    parsed = {}
    def review(key, callback):
        if not records[key]["exists"]:
            missing.append(key)
            checks[key] = "MISSING"
            return
        try:
            parsed[key] = callback(paths[key])
            checks[key] = "STRUCTURE_MATCH"
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            checks[key] = "REVIEW_REQUIRED"
            errors.append(f"{key}: {exc}")
    def native(path):
        rows = [tuple12([int(v.strip()) for v in m.group(1).split(",")])
                for m in NATIVE_RE.finditer(read_bytes(path).decode("utf-8-sig"))]
        require(len(rows) == len(set(rows)) == 910, "expected 910 unique native indices")
        return len(rows)
    def target(path, count):
        keys = key_file(path, f)
        require(len(keys) == count, f"expected {count} targets, got {len(keys)}")
        return keys
    def master_list(path):
        keys = key_file(path, f, allow_kira_comment=True)
        require(keys == masters, "master set differs from registered final60")
        return len(keys)
    def coefficients(path):
        obj = read_json(path)
        expected = {"projected_native_terms": 910, "bridge_unique_kira_targets": 944,
                    "exact944_targets": 944, "mandatory_boundary_targets": 971,
                    "final60_forms": 60, "nonzero_final60_coefficients": 60,
                    "reduction_masters_final": 60, "nonzero_extra_master_coefficients": []}
        # nonzero_extra_master_coefficients is a count in some historical writers.
        extras = obj.get("nonzero_extra_master_coefficients")
        require(extras == [] or type(extras) is int and extras == 0, "extra master coefficients")
        require(obj.get("pass") is True and all(obj.get(k) == v for k, v in expected.items()
                if k != "nonzero_extra_master_coefficients"), "historical synthesis summary mismatch")
        require(isinstance(obj.get("checks"), dict) and obj["checks"]
                and all(v is True for v in obj["checks"].values()), "historical checks not all PASS")
        rows = obj["basis_terms"]
        keys = [tuple12(r["indices"]) for r in rows]
        require(len(keys) == len(set(keys)) == 60 and set(keys) == masters,
                "coefficient rows differ from registered final60")
        require(all(isinstance(r.get("coefficient"), str) and r["coefficient"].strip()
                    and r.get("nonzero") is True and r["coefficient"].strip() != "0"
                    for r in rows), "missing/invalid historical coefficient row")
        return len(keys)
    def api_report(path):
        obj = read_json(path)
        require(obj.get("pass") is True and obj.get("family") == f
                and obj.get("native_terms") == 910 and obj.get("bridge_unique_targets") == 944
                and obj.get("reduction_masters") == 60 and obj.get("nonzero_final_coefficients") == 60
                and obj.get("extra_nonzero_masters") == 0 and obj.get("coefficient_mismatches") == []
                and obj.get("checks", {}).get("all_60_coefficients_match_reference_exactly") is True,
                "Q01 API comparison summary mismatch")
        return 60
    review("native", native)
    review("targets944", lambda p: target(p, 944))
    review("mandatory971", lambda p: target(p, 971))
    review("masters_final", master_list)
    # Raw master list may be absent from older validated d+1 run.
    if records["raw_masters"]["exists"]:
        review("raw_masters", master_list)
    review("coefficient_json", coefficients)
    review("api_validation", api_report)
    if "mandatory971" in parsed and "targets944" in parsed:
        if (parsed["targets944"] | masters) != parsed["mandatory971"]:
            errors.append("mandatory971 does not contain original944 and registered masters")
    if records["config"]["exists"]:
        if records["config"].get("sha256") == definitions["families"][f]["source_config_sha256"]:
            checks["config"] = "PIN_MATCH"
        else:
            checks["config"] = "ORDERED_CONFIG_REVIEW_REQUIRED"
            errors.append("d+1 config does not match original complete YAML pin; compare ordered definitions")
    else:
        missing.append("config")
    if not form_candidates:
        missing.append("form")
    if not records["kinematics"]["exists"]:
        missing.append("kinematics")
    elif records["kinematics"].get("sha256") == sha(definitions["kinematics_yaml"].encode("utf-8")):
        checks["kinematics"] = "PIN_MATCH"
    else:
        checks["kinematics"] = "REVIEW_REQUIRED"
        errors.append("kinematics YAML differs from registered rendering; compare semantics before reuse")
    form_graph = None
    if not errors and not missing and records["form"]["exists"]:
        try:
            form_graph = audit_form_graph(paths["form"], f, masters, parsed["mandatory971"])
            records["form"] = pinned_record(root, paths["form"])
            if not form_graph["closure"]:
                errors.append("saved FORM target dependency closure incomplete")
            checks["form_graph"] = "STRUCTURE_MATCH" if form_graph["closure"] else "REVIEW_REQUIRED"
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
            errors.append(f"form_graph: {exc}")
            checks["form_graph"] = "REVIEW_REQUIRED"
    elif not records["form"]["exists"]:
        missing.append("exact_preferred_form")
    # Never call historical metadata an exact independently replayed proof.
    state = ("REVIEW_REQUIRED" if errors else "HISTORICAL_ARTIFACTS_INCOMPLETE" if missing
             else "HISTORICAL_STRUCTURE_MATCH_EXACT_REPLAY_PENDING")
    return {"status": state, "files": records, "form_candidates": form_candidates,
            "config_origin": config_origin, "form_graph": form_graph,
            "checks": checks, "missing": missing, "errors": errors,
            "native_index_count": parsed.get("native"),
            "canonical_target_count": len(parsed["targets944"]) if "targets944" in parsed else None,
            "boundary_target_count": len(parsed["mandatory971"]) if "mandatory971" in parsed else None,
            "historical_coefficient_rows_matching_basis": parsed.get("coefficient_json"),
            "exact_replay_performed": False, "archive_registered": False}


def build_inventory(root=ROOT):
    root = Path(root).resolve()
    families, diagram_map, definitions, catalogue, manifest = load_scope(root)
    topology_rows = read_json(root / TOPOLOGIES)["diagrams"]
    topology_by_id = {r["id"]: r for r in topology_rows}
    require(len(topology_rows) == len(topology_by_id) == 72
            and set(topology_by_id) == set(EXPECTED_IDS), "topology scope mismatch")
    projects = discover_projects(root, families)
    reports = discover_reports(root, families)
    for f, row in families.items():
        source = row["registered_master_source"]
        source_paths = [root / source] if source.startswith("output/") else [
            root / source, root / "output" / source, root / "output/three_loop_integral_family_audit" / source]
        row.update(registered_master_source_candidates=[path_record(root, p) for p in source_paths],
                   project_candidates=projects[f], report_candidates=reports[f],
                   coverage_status="UNVERIFIED_NO_EXACT_TARGET_MATCH")
    q01 = q01_inventory(root, catalogue, definitions)
    diagrams = []
    for item in manifest["files"]:
        g = item["diagram_id"]
        f = diagram_map[g]
        row = {"diagram_id": g, "physical_family": item["physical_family"],
               "family": f["family"], "basis_id": f["basis_id"],
               "definition_sha256": f["definition_sha256"],
               "coefficient_slots": f["master_count"],
               "formal_input": check_input(root, item, topology_by_id[g])}
        row.update(diagram_sources(root, g, f["definition_sha256"]))
        if g == "Q01":
            row["historical_reference_status"] = q01["status"]
            row["historical_canonical_target_count"] = q01["canonical_target_count"]
        diagrams.append(row)
    categories = {}
    for row in diagrams:
        cat = "Q" if row["diagram_id"].startswith("Q") else "VP" if row["diagram_id"].startswith("VP") else "LBL"
        c = categories.setdefault(cat, {"diagrams": 0, "families": set(), "coefficient_slots": 0})
        c["diagrams"] += 1
        c["families"].add(row["family"])
        c["coefficient_slots"] += row["coefficient_slots"]
    for c in categories.values():
        c["family_summed_masters"] = sum(families[f]["master_count"] for f in c["families"])
        c["families"] = len(c["families"])
    input_ok = sum(x["formal_input"]["status"] == "MATCH" for x in diagrams)
    summary = {
        "families": len(families), "diagrams": len(diagrams), "formal_inputs_matching": input_ok,
        "family_summed_masters": sum(x["master_count"] for x in families.values()),
        "diagram_coefficient_slots": sum(x["coefficient_slots"] for x in diagrams),
        "diagrams_with_projected_artifact": sum(x["projected_artifact_present"] for x in diagrams),
        "diagrams_with_native_indices": sum(x["native_index_artifact_present"] for x in diagrams),
        "diagram_states": dict(Counter(x["state"] for x in diagrams)),
        "families_with_form_candidates": sum(any(p["candidate_kind"] == "FORM_EXPORT_PRESENT_UNVERIFIED"
                                               for p in x["project_candidates"]) for x in families.values()),
        "families_with_table_candidates": sum(any(p["table_and_id2int_present"]
                                                for p in x["project_candidates"]) for x in families.values()),
        "q01_reference_status": q01["status"], "new_reduction_target_count": None,
        "archive_registered_diagrams": 0, "categories": categories,
    }
    return {"schema_version": 1,
            "status": "COEFFICIENT_INVENTORY_COMPLETE_NOT_COEFFICIENT_PROOF" if input_ok == 72 else
                      "COEFFICIENT_INVENTORY_INPUT_REVIEW_REQUIRED",
            "catalogue_sha256": CATALOGUE_SHA, "definitions_sha256": DEFINITIONS_SHA,
            "input_manifest_sha256": sha(read_bytes(root / INPUT_MANIFEST)),
            "topologies_sha256": sha(read_bytes(root / TOPOLOGIES)),
            "scope_note": "Expected named diagram artifacts; shallow project/report discovery only; Q01 saved FORM dependency closure checked when prerequisites match; no other exact rule coverage, routing proof, or coefficient replay. Missing means not found at inspected paths.",
            "solver_executed": False, "existing_artifacts_modified": False,
            "summary": summary, "q01_reference": q01,
            "diagrams": diagrams, "families": list(families.values())}


def main():
    report = build_inventory()
    directory = ROOT / "output/three_loop_coefficient_inventory"
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory / f"three_loop_coefficient_inventory_{time.time_ns()}.json"
    with dest.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(report["status"], json.dumps(report["summary"], ensure_ascii=False), flush=True)
    print("Q01_REFERENCE", json.dumps({k: v for k, v in report["q01_reference"].items()
                                      if k not in ("files", "form_candidates")}, ensure_ascii=False), flush=True)
    print("report:", dest, flush=True)
    return 0 if report["summary"]["formal_inputs_matching"] == 72 else 1


if __name__ == "__main__":
    raise SystemExit(main())
