"""Import the pinned historical Q01 exact coefficients without a new solve.

The output is a candidate archive, not a new independent IBP or coefficient
replay proof. Preserve historical source text and canonical rational forms.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import time

import sympy as sp

from examples import three_loop_coefficient_inventory as inv

ROOT = inv.ROOT
FAMILY = "Q01_full"
DIAGRAM = "Q01"
RECEIPT = "output/three_loop_coefficient_inventory/three_loop_coefficient_inventory_1798667915914658200.json"
RECEIPT_SHA = "947c1b8a293a049e25c389dffad701304c1d74ba9d78db51600df30c4bd1d326"
EXPECTED = {"target_count": 971, "master_count": 60, "rule_count": 874,
            "zero_rule_count": 37, "resolved_target_count": 971, "closure": True,
            "unresolved_targets": [], "missing_dependencies": [],
            "exact_coefficients_replayed": False}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_recorded_closure(report):
    ref = report["q01_reference"]
    require(report["catalogue_sha256"] == inv.CATALOGUE_SHA
            and report["definitions_sha256"] == inv.DEFINITIONS_SHA,
            "inventory registered scope differs")
    require(ref["status"] == "HISTORICAL_STRUCTURE_MATCH_EXACT_REPLAY_PENDING"
            and not ref["errors"] and not ref["missing"]
            and ref["historical_coefficient_rows_matching_basis"] == 60
            and not ref["archive_registered"] and not ref["exact_replay_performed"],
            "inventory Q01 gate failed")
    require(all(ref["form_graph"].get(k) == v for k, v in EXPECTED.items()),
            "inventory FORM closure differs")
    return ref


def verify_current_inputs(root, catalogue, definitions):
    receipt = root / RECEIPT
    data = inv.read_bytes(receipt)
    require(inv.sha(data) == RECEIPT_SHA, "host inventory receipt hash mismatch")
    recorded = check_recorded_closure(json.loads(data))
    current = inv.q01_inventory(root, catalogue, definitions)
    require(current["status"] == recorded["status"] and not current["errors"]
            and not current["missing"] and current["form_graph"] == recorded["form_graph"]
            and current["checks"] == recorded["checks"]
            and current["config_origin"] == recorded["config_origin"],
            "current Q01 structural audit differs from pinned host receipt")
    require(current["files"] == recorded["files"],
            "historical source files changed since pinned inventory")
    return current


def rational_expression(text, names):
    """Parse ONLY exact scalar arithmetic, never eval or general sympify."""
    require(isinstance(text, str) and 0 < len(text) <= 100000, "invalid coefficient length")
    symbols = {n: sp.Symbol(n) for n in names}
    require(all(re.fullmatch(r"[A-Za-z_]\w*", n, re.ASCII) for n in names),
            "invalid coefficient symbol")
    # Whitespace inside Fermat output is layout only. Remove line breaks but
    # preserve spaces between tokens so malformed adjacent tokens fail.
    source = " ".join(text.split()).replace("^", "**")
    tree = ast.parse(source, mode="eval")
    require(sum(1 for _ in ast.walk(tree)) <= 30000, "coefficient syntax too large")
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return sp.Integer(node.value)
        if isinstance(node, ast.Name) and node.id in symbols:
            return symbols[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            x = visit(node.operand)
            return x if isinstance(node.op, ast.UAdd) else -x
        if isinstance(node, ast.BinOp):
            a, b = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add): return a + b
            if isinstance(node.op, ast.Sub): return a - b
            if isinstance(node.op, ast.Mult): return a * b
            if isinstance(node.op, ast.Div):
                require(b != 0, "zero coefficient denominator")
                return a / b
            if isinstance(node.op, ast.Pow):
                require(b.is_Integer and abs(int(b)) <= 1024, "noninteger/excessive exponent")
                require(a != 0 or b >= 0, "zero raised to negative power")
                return a ** b
        raise ValueError(f"unsupported coefficient token: {type(node).__name__}")
    expr = sp.cancel(visit(tree.body))
    num, den = sp.fraction(expr)
    require(den != 0 and not expr.has(sp.nan, sp.zoo, sp.oo, -sp.oo),
            "invalid rational coefficient")
    # Verify rational-polynomial representation, including constant-only rows.
    generators = sorted(expr.free_symbols, key=str) or [sp.Dummy("constant")]
    sp.Poly(num, *generators, domain=sp.QQ)
    sp.Poly(den, *generators, domain=sp.QQ)
    return expr, num, den


def build_rows(reference, master_keys, family=FAMILY):
    by_key = {}
    names = reference["projected_coefficient_symbols_after_D_to_d_normalization"]
    require(isinstance(names, list) and all(isinstance(n, str) for n in names)
            and "D" not in names, "invalid normalized source symbols")
    allowed = set(names) | {"d", "z"}
    for row in reference["basis_terms"]:
        key = inv.tuple12(row["indices"])
        require(key not in by_key and row.get("final60") is True, "duplicate/nonfinal coefficient row")
        declared = row["symbols"]
        require(isinstance(declared, list) and all(isinstance(n, str) for n in declared)
                and set(declared) <= allowed, "unexpected row symbols")
        require(row["integral"] == family + "[" + ",".join(map(str, key)) + "]",
                "coefficient integral/index mismatch")
        expr, num, den = rational_expression(row["coefficient"], declared)
        saved_num, saved_den = sp.sstr(num), sp.sstr(den)
        roundtrip = rational_expression(f"({saved_num})/({saved_den})", declared)[0]
        require(roundtrip == expr, "canonical rational serialization roundtrip mismatch")
        nonzero = expr != 0
        require(row["nonzero"] is nonzero, "stored nonzero marker differs from exact expression")
        by_key[key] = {
            "indices": list(key), "integral": row["integral"],
            "source_coefficient": row["coefficient"],
            "source_format": row.get("coefficient_format", "historical_exact_text"),
            "numerator": saved_num, "denominator": saved_den,
            "symbols": sorted(map(str, expr.free_symbols)),
            "nonzero": nonzero, "source_contributions": row.get("source_contributions"),
            "latex": sp.latex(expr),
        }
    require(len(master_keys) == len(set(master_keys)) and set(by_key) == set(master_keys),
            "coefficient rows do not cover registered master keys")
    return [{"master_number": j, **by_key[key]} for j, key in enumerate(master_keys, 1)]


def path_ends(path, expected):
    return isinstance(path, str) and (
        path.replace("\\", "/") == expected or path.replace("\\", "/").endswith("/" + expected)
    )


def build_archive(root=ROOT):
    root = Path(root).resolve()
    families, diagrams, definitions, catalogue, manifest = inv.load_scope(root)
    audit = verify_current_inputs(root, catalogue, definitions)
    files = audit["files"]
    src = inv.read_json(root / files["coefficient_json"]["path"])
    api = inv.read_json(root / files["api_validation"]["path"])
    for obj, field, name in ((src, "source", "native"), (src, "form_export", "form"),
                             (src, "masters_file", "masters_final"),
                             (api, "form_export", "form"), (api, "masters_file", "masters_final"),
                             (api, "reference", "coefficient_json")):
        require(path_ends(obj.get(field), files[name]["path"]), f"historical {field} path mismatch")
    c = next(c for c in catalogue["families"] if c["family"] == FAMILY)
    keys = [inv.parse_key(x, FAMILY) for x in c["masters"]]
    rows = build_rows(src, keys)
    require(len(rows) == 60 and all(r["nonzero"] for r in rows), "expected historical nonzero60")
    # Check source bytes again after reading and normalization.
    for rec in files.values():
        require(rec["exists"] and inv.sha(inv.read_bytes(root / rec["path"])) == rec["sha256"],
                f"source changed during import: {rec['path']}")
    formal = next(r for r in manifest["files"] if r["diagram_id"] == DIAGRAM)
    topo = inv.read_json(root / inv.TOPOLOGIES)["diagrams"]
    topology = next(r for r in topo if r["id"] == DIAGRAM)
    input_rec = inv.check_input(root, formal, topology)
    require(input_rec["status"] == "MATCH", "Q01 formal input binding mismatch")
    return {
        "schema_version": 1, "status": "HISTORICAL_EXACT_COEFFICIENT_ARCHIVE_CANDIDATE",
        "diagram_id": DIAGRAM, "family_id": FAMILY, "basis_id": c["basis_id"],
        "definition_sha256": families[FAMILY]["definition_sha256"],
        "catalogue_sha256": inv.CATALOGUE_SHA, "definitions_sha256": inv.DEFINITIONS_SHA,
        "master_count": 60, "nonzero_count": 60, "coefficient_count": 60,
        "registered_master_set_sha256": c["normalized_set_sha256"],
        "definition": definitions["families"][FAMILY],
        "loop_momenta": definitions["loop_momenta"],
        "inverse_propagator_convention": definitions["inverse_propagator_convention"],
        "kinematics_yaml": definitions["kinematics_yaml"],
        "formal_input": input_rec,
        "scope": {
            "quantity": "historical Q01 projected scalar integral sum in registered Kira coordinates",
            "dimension_symbol": "d", "source_dimension_alias": "D",
            "mass_normalization": "Kira symbol_to_replace_by_one: m2",
            "source_symbols": src["projected_coefficient_symbols_after_D_to_d_normalization"],
            "overall_physical_prefactor": None,
            "overall_physical_prefactor_status": "NOT_RECONCILED_WITH_FORMAL_AMPLITUDE",
            "renormalized_F2": False,
            "integral_measure_document_convention": r"d^d k d^d l d^d r/(i\pi^{d/2})^3",
            "note": "Native-to-Kira sign/permutation/ISP expansion included by historical synthesis. No new physical factor inserted; do not infer complete amplitude normalization.",
        },
        "provenance": {"inventory_receipt_path": RECEIPT, "inventory_receipt_sha256": RECEIPT_SHA,
                       "source_files": files, "form_graph": audit["form_graph"],
                       "historical_exact_synthesis_pass": True,
                       "historical_api_exact_comparison_pass": True,
                       "current_rational_representation_validated": True,
                       "fresh_exact_coefficient_replay": False,
                       "registry_promoted": False},
        "coefficients": rows,
    }


def render_markdown(archive):
    lines = ["# Q01 exact master-coefficient archive candidate", "",
             "Historical exact coefficients, imported without a new IBP or coefficient solve.",
             "The normalization is the saved projected scalar sum; the overall physical prefactor is not reconciled.",
             "This is not the renormalized physical F2(0).", "",
             "Basis: `" + archive["basis_id"] + "`; definition SHA256: `" + archive["definition_sha256"] + "`.", "",
             r"$$", r"\widetilde{\mathcal A}_{Q01}=\sum_{j=1}^{60} C_{Q01,j}M_{Q01,j}", r"$$", "",
             r"$$", r"M_{Q01,j}=I_{Q01\_full}(a_{j,1},\ldots,a_{j,12})", r"$$", "",
             "$$", r"P_i=Q_i^2-m_i^2,\qquad I_{Q01\_full}(a)=\int\frac{d^dk\,d^dl\,d^dr}{(i\pi^{d/2})^3}\prod_{i=1}^{12}P_i^{-a_i}", "$$", "",
             "$$", r"p^2=m^2,\qquad q^2=zm^2,\qquad p\cdot q=-zm^2/2,\qquad d=4-2\epsilon", "$$", "",
             "The integral measure is the registered basis document convention, not a determination of the overall physical amplitude normalization.", "",
             "Registered inverse propagators (ordered; convention Q^2 - mass squared):", "",
             "| Slot | Momentum | Mass squared |", "|---:|---|---|"]
    for i, p in enumerate(archive["definition"]["propagators"], 1):
        lines.append(f"| {i} | `{p['momentum']}` | `{p['mass']}` |")
    lines += ["", "Kinematics: `m2` replaced by one in Kira; dimension `d` (native `D`).",
              "", "## Coefficients in registered catalogue order", ""]
    for r in archive["coefficients"]:
        j = r["master_number"]
        a = ",".join(map(str, r["indices"]))
        lines += [f"### Master {j}", "", "$$", f"M_{{Q01,{j}}}=I_{{Q01\\_full}}({a})",
                  "$$", "", "$$", f"C_{{Q01,{j}}}={r['latex']}", "$$", ""]
    lines += ["## Evidence", "",
              "Inventory receipt SHA256: `" + archive["provenance"]["inventory_receipt_sha256"] + "`.", "",
              "Saved FORM: 971/971 target dependency closure to the 60 registered masters or zero.",
              "The historical exact API comparison passed for all 60 coefficients; no fresh exact re-synthesis was performed.", "",
              "| Source | SHA256 |", "|---|---|"]
    for key, rec in archive["provenance"]["source_files"].items():
        lines.append(f"| {key}: `{rec['path']}` | `{rec['sha256']}` |")
    return "\n".join(lines) + "\n"


def main():
    archive = build_archive()
    out = ROOT / "output/three_loop_coefficient_archive" / f"Q01_{time.time_ns()}"
    out.mkdir(parents=True, exist_ok=False)
    json_path = out / "Q01.json"
    md_path = out / "Q01.md"
    json_path.write_text(json.dumps(archive, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(archive), encoding="utf-8", newline="\n")
    print("Q01_HISTORICAL_EXACT_ARCHIVE_CANDIDATE", json.dumps({
        "basis": archive["basis_id"], "coefficients": archive["coefficient_count"],
        "nonzero": archive["nonzero_count"], "fresh_exact_replay": False,
        "registry_promoted": False, "json_sha256": inv.sha(json_path.read_bytes()),
        "markdown_sha256": inv.sha(md_path.read_bytes())}), flush=True)
    print("archive:", json_path, flush=True)
    print("formulas:", md_path, flush=True)


if __name__ == "__main__":
    main()
