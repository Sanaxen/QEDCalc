"""Executable canonical-family registry overlay.

Quenched, VP1, VP2/VP22 and external LBL three-loop families are discovered and
re-proven automatically from exact algebraic witnesses. Q01 keeps its dedicated
stronger mapper checks.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

from three_loop.integral_family_classification import Q01_CANONICAL_PROPAGATORS
from three_loop.lbl_family_autodiscovery import audit_lbl_family_autodiscovery
from three_loop.quenched_family_autodiscovery import audit_quenched_family_autodiscovery
from three_loop.vp1_family_autodiscovery import audit_vp1_family_autodiscovery
from three_loop.vp2_double_family_autodiscovery import audit_vp2_double_family_autodiscovery

Q01_MASTER_BASIS = "Q01_final60"
Q01_CANONICAL_FAMILY = "Q01_full"
Q02_MASTER_BASIS = "Q02_final31"
Q02_CANONICAL_FAMILY = "Q02_full"
Q03_MASTER_BASIS = "Q03_final136"
Q03_CANONICAL_FAMILY = "Q03_full"
Q04_MASTER_BASIS = "Q04_final92"
Q04_CANONICAL_FAMILY = "Q04_full"
Q05_MASTER_BASIS = "Q05_final31"
Q05_CANONICAL_FAMILY = "Q05_full"
Q06_MASTER_BASIS = "Q06_final91"
Q06_CANONICAL_FAMILY = "Q06_full"
Q07_MASTER_BASIS = "Q07_final30"
Q07_CANONICAL_FAMILY = "Q07_full"
Q08_MASTER_BASIS = "Q08_final12"
Q08_CANONICAL_FAMILY = "Q08_full"
Q09_MASTER_BASIS = "Q09_final32"
Q09_CANONICAL_FAMILY = "Q09_full"
Q10_MASTER_BASIS = "Q10_final13"
Q10_CANONICAL_FAMILY = "Q10_full"
Q11_MASTER_BASIS = "Q11_final129"
Q11_CANONICAL_FAMILY = "Q11_full"
Q12_MASTER_BASIS = "Q12_final63"
Q12_CANONICAL_FAMILY = "Q12_full"
Q13_MASTER_BASIS = "Q13_final229"
Q13_CANONICAL_FAMILY = "Q13_full"
Q14_MASTER_BASIS = "Q14_final202"
Q14_CANONICAL_FAMILY = "Q14_full"
Q15_MASTER_BASIS = "Q15_final86"
Q15_CANONICAL_FAMILY = "Q15_full"
Q16_MASTER_BASIS = "Q16_final203"
Q16_CANONICAL_FAMILY = "Q16_full"
Q17_MASTER_BASIS = "Q17_final61"
Q17_CANONICAL_FAMILY = "Q17_full"
Q18_MASTER_BASIS = "Q18_final36"
Q18_CANONICAL_FAMILY = "Q18_full"
Q19_MASTER_BASIS = "Q19_final121"
Q19_CANONICAL_FAMILY = "Q19_full"
Q20_MASTER_BASIS = "Q20_final38"
Q20_CANONICAL_FAMILY = "Q20_full"
Q22_MASTER_BASIS = "Q22_final30"
Q22_CANONICAL_FAMILY = "Q22_full"
Q24_MASTER_BASIS = "Q24_final271"
Q24_CANONICAL_FAMILY = "Q24_full"
VP03_MASTER_BASIS = "VP03_final17"
VP03_CANONICAL_FAMILY = "VP03_full"
VP04_MASTER_BASIS = "VP04_final15"
VP04_CANONICAL_FAMILY = "VP04_full"
VP01_MASTER_BASIS = "VP01_final28"
VP01_CANONICAL_FAMILY = "VP01_full"
VP02_MASTER_BASIS = "VP02_final30"
VP02_CANONICAL_FAMILY = "VP02_full"

Q28_MASTER_BASIS = "Q28_final12"
Q28_CANONICAL_FAMILY = "Q28_full"
VP07_MASTER_BASIS = "VP07_final32"
VP07_CANONICAL_FAMILY = "VP07_full"
VP08_MASTER_BASIS = "VP08_final29"
VP08_CANONICAL_FAMILY = "VP08_full"
VP4A_MASTER_BASIS = "VP4A_final10"
VP4A_CANONICAL_FAMILY = "VP4A_full"
VP4B_MASTER_BASIS = "VP4B_final14"
VP4B_CANONICAL_FAMILY = "VP4B_full"
VP4C_MASTER_BASIS = "VP4C_final10"
VP4C_CANONICAL_FAMILY = "VP4C_full"
VP22_MASTER_BASIS = "VP22_final9"
VP22_CANONICAL_FAMILY = "VP22_full"
LBL01_MASTER_BASIS = "LBL01_final124"
LBL01_CANONICAL_FAMILY = "LBL01_full"
LBL03_MASTER_BASIS = "LBL03_final204"
LBL03_CANONICAL_FAMILY = "LBL03_full"
LBL04_MASTER_BASIS = "LBL04_final204"
LBL04_CANONICAL_FAMILY = "LBL04_full"
LBL05_MASTER_BASIS = "LBL05_final204"
LBL05_CANONICAL_FAMILY = "LBL05_full"
LBL06_MASTER_BASIS = "LBL06_final124"
LBL06_CANONICAL_FAMILY = "LBL06_full"

Q21_MASTER_BASIS = "Q21_final43"
Q21_CANONICAL_FAMILY = "Q21_full"
Q27_MASTER_BASIS = "Q27_final121"
Q27_CANONICAL_FAMILY = "Q27_full"
Q29_MASTER_BASIS = "Q29_final133"
Q29_CANONICAL_FAMILY = "Q29_full"

Q23_MASTER_BASIS = "Q23_final159"
Q23_CANONICAL_FAMILY = "Q23_full"

Q30_MASTER_BASIS = "Q30_final63"
Q30_CANONICAL_FAMILY = "Q30_full"

LBL02_MASTER_BASIS = "LBL02_final204"
LBL02_CANONICAL_FAMILY = "LBL02_full"

from three_loop import master_basis_correction_policy as correction_policy
from three_loop import vp05_registration_policy as vp05_policy
from three_loop import vp03_operational_review_policy as vp03_policy
VP05_MASTER_BASIS = vp05_policy.BASIS
VP05_CANONICAL_FAMILY = vp05_policy.FAMILY


def _master_basis_id(family_id: str) -> str | None:
    if family_id == Q01_CANONICAL_FAMILY:
        return Q01_MASTER_BASIS
    if family_id == Q02_CANONICAL_FAMILY:
        return Q02_MASTER_BASIS
    if family_id == Q03_CANONICAL_FAMILY:
        return Q03_MASTER_BASIS
    if family_id == Q04_CANONICAL_FAMILY:
        return Q04_MASTER_BASIS
    if family_id == Q05_CANONICAL_FAMILY:
        return Q05_MASTER_BASIS
    if family_id == Q06_CANONICAL_FAMILY:
        return Q06_MASTER_BASIS
    if family_id == Q07_CANONICAL_FAMILY:
        return Q07_MASTER_BASIS
    if family_id == Q08_CANONICAL_FAMILY:
        return Q08_MASTER_BASIS
    if family_id == Q09_CANONICAL_FAMILY:
        return Q09_MASTER_BASIS
    if family_id == Q10_CANONICAL_FAMILY:
        return Q10_MASTER_BASIS
    if family_id == Q11_CANONICAL_FAMILY:
        return Q11_MASTER_BASIS
    if family_id == Q12_CANONICAL_FAMILY:
        return Q12_MASTER_BASIS
    if family_id == Q13_CANONICAL_FAMILY:
        return Q13_MASTER_BASIS
    if family_id == Q14_CANONICAL_FAMILY:
        return Q14_MASTER_BASIS
    if family_id == Q15_CANONICAL_FAMILY:
        return Q15_MASTER_BASIS
    if family_id == Q16_CANONICAL_FAMILY:
        return Q16_MASTER_BASIS
    if family_id == Q17_CANONICAL_FAMILY:
        return Q17_MASTER_BASIS
    if family_id == Q18_CANONICAL_FAMILY:
        return Q18_MASTER_BASIS
    if family_id == Q19_CANONICAL_FAMILY:
        return Q19_MASTER_BASIS
    if family_id == Q20_CANONICAL_FAMILY:
        return Q20_MASTER_BASIS
    if family_id == Q22_CANONICAL_FAMILY:
        return Q22_MASTER_BASIS
    if family_id == Q24_CANONICAL_FAMILY:
        return Q24_MASTER_BASIS
    if family_id == VP03_CANONICAL_FAMILY:
        return VP03_MASTER_BASIS
    if family_id == VP04_CANONICAL_FAMILY:
        return VP04_MASTER_BASIS
    if family_id == VP01_CANONICAL_FAMILY:
        return VP01_MASTER_BASIS
    if family_id == VP02_CANONICAL_FAMILY:
        return VP02_MASTER_BASIS
    if family_id == Q28_CANONICAL_FAMILY:
        return Q28_MASTER_BASIS
    if family_id == VP07_CANONICAL_FAMILY:
        return VP07_MASTER_BASIS
    if family_id == VP08_CANONICAL_FAMILY:
        return VP08_MASTER_BASIS
    if family_id == VP4A_CANONICAL_FAMILY:
        return VP4A_MASTER_BASIS
    if family_id == VP4B_CANONICAL_FAMILY:
        return VP4B_MASTER_BASIS
    if family_id == VP4C_CANONICAL_FAMILY:
        return VP4C_MASTER_BASIS
    if family_id == VP22_CANONICAL_FAMILY:
        return VP22_MASTER_BASIS
    if family_id == LBL01_CANONICAL_FAMILY:
        return LBL01_MASTER_BASIS
    if family_id == LBL03_CANONICAL_FAMILY:
        return LBL03_MASTER_BASIS
    if family_id == LBL04_CANONICAL_FAMILY:
        return LBL04_MASTER_BASIS
    if family_id == LBL05_CANONICAL_FAMILY:
        return LBL05_MASTER_BASIS
    if family_id == LBL06_CANONICAL_FAMILY:
        return LBL06_MASTER_BASIS
    if family_id == Q21_CANONICAL_FAMILY:
        return Q21_MASTER_BASIS
    if family_id == Q27_CANONICAL_FAMILY:
        return Q27_MASTER_BASIS
    if family_id == Q29_CANONICAL_FAMILY:
        return Q29_MASTER_BASIS
    if family_id == Q23_CANONICAL_FAMILY:
        return Q23_MASTER_BASIS
    if family_id == Q30_CANONICAL_FAMILY:
        return Q30_MASTER_BASIS
    if family_id == LBL02_CANONICAL_FAMILY:
        return LBL02_MASTER_BASIS
    if family_id == VP05_CANONICAL_FAMILY:
        return VP05_MASTER_BASIS
    return None


def _basis_review(family_id: str) -> dict[str, Any]:
    if family_id in correction_policy.CORRECTIONS:
        return {"master_basis_certification": correction_policy.metadata(family_id)}
    if family_id == VP05_CANONICAL_FAMILY:
        return {"master_basis_certification": vp05_policy.metadata()}
    if family_id == VP03_CANONICAL_FAMILY:
        return {"master_basis_certification": vp03_policy.metadata()}
    return {}


def _evidence(family_id: str, witness: dict[str, Any], mode: str) -> str:
    if family_id == Q01_CANONICAL_FAMILY:
        return (
            "Exact Q01-family mapper witness: "
            f"reflection={witness['reflection']}; "
            f"loops={witness['loop_momentum_transform']}; "
            f"external={witness['external_momentum_transform']}; "
            f"physical permutation={witness['physical_propagator_permutation']}; "
            "P1..P12 exact and native ISP bridge exact."
        )
    return (
        f"Exact autodiscovery witness ({mode}) for {family_id}: "
        f"reflection={witness['reflection']}; "
        f"loops={witness['loop_momentum_transform']}; "
        f"external={witness['external_momentum_transform']}; "
        f"physical->canonical={witness['physical_to_canonical_mapping']}; "
        "canonical P1..P12 exact."
    )


def _apply_auto_records(
    *,
    auto: dict[str, Any],
    records: list[dict[str, Any]],
    errors: list[str],
    q01_special: bool,
) -> dict[str, Any]:
    record_by_id = {str(rec.get("diagram_id")): rec for rec in records}
    registry = auto.get("canonical_registry", {})

    for auto_rec in auto.get("records", []):
        diagram_id = str(auto_rec.get("diagram_id"))
        family_id = str(auto_rec.get("canonical_integral_family_id"))
        representative = str(auto_rec.get("representative"))
        mode = str(auto_rec.get("promotion_mode"))
        witness = auto_rec.get("witness")
        rec = record_by_id.get(diagram_id)
        family = registry.get(family_id)

        if rec is None:
            errors.append(f"{diagram_id}: missing global classification record")
            continue
        if family is None:
            errors.append(f"{diagram_id}: missing autodiscovery registry family {family_id}")
            continue
        if witness is None:
            errors.append(f"{diagram_id}: missing autodiscovery witness")
            continue

        if q01_special and family_id == Q01_CANONICAL_FAMILY:
            if not all(witness.get("propagator_exact_match", [])):
                errors.append(f"{diagram_id}: Q01 P1..P12 witness is not exact")
                continue
            if not all(witness.get("isp_bridge_exact_match", [])):
                errors.append(f"{diagram_id}: Q01 ISP bridge witness is not exact")
                continue
            canonical_basis = list(Q01_CANONICAL_PROPAGATORS)
            physical_mapping = None
            requires_new_aux = False
            sign_text = (
                "Exact denominator equality after the recorded reflection/momentum map; "
                "Q01 Kira physical sign convention and ISP bridge are inherited unchanged."
            )
        else:
            exact = witness.get("propagator_exact_match", [])
            if not exact or not all(exact):
                errors.append(f"{diagram_id}: {family_id} P1..P12 witness is not exact")
                continue
            canonical_basis = list(family.get("canonical_propagators", []))
            if len(canonical_basis) != 12:
                errors.append(
                    f"{diagram_id}: {family_id} canonical basis has {len(canonical_basis)} entries, expected 12"
                )
                continue
            physical_mapping = list(witness["physical_to_canonical_mapping"])
            requires_new_aux = True
            sign_text = (
                "Topology physical denominators map exactly to the canonical basis; "
                "duplicate physical powers are aggregated when the recorded mapping repeats an index."
            )

        master_basis = _master_basis_id(family_id)
        update = {
            "classification_status": "confirmed",
            "canonical_integral_family_id": family_id,
            "canonical_propagator_basis": canonical_basis,
            "loop_momentum_transform": dict(witness["loop_momentum_transform"]),
            "external_momentum_transform": dict(witness["external_momentum_transform"]),
            "sign_normalization_transform": sign_text,
            "symmetry_representative": representative,
            "existing_kira_family_reusable": True,
            "requires_new_auxiliary_basis": requires_new_aux,
            "master_basis_id": master_basis,
            "canonical_equivalence_witness": witness,
            "evidence": _evidence(family_id, witness, mode),
        }
        if physical_mapping is not None:
            update["physical_to_canonical_mapping"] = physical_mapping
        update.update(_basis_review(family_id))
        rec.update(update)

    return registry


def apply_confirmed_family_registry(rows: list[dict[str, Any]], audit: dict[str, Any]) -> list[str]:
    """Overlay every automatically proven three-loop canonical-family mapping."""
    errors: list[str] = []
    records = audit.get("records", [])

    quenched = audit_quenched_family_autodiscovery(rows)
    if not quenched.get("audit_pass"):
        errors.extend(str(item) for item in quenched.get("errors", []))
        if not quenched.get("errors"):
            errors.append("quenched canonical-family autodiscovery failed")
        audit["canonical_registry"] = {}
        return errors

    vp1 = audit_vp1_family_autodiscovery(rows)
    if not vp1.get("audit_pass"):
        errors.extend(str(item) for item in vp1.get("errors", []))
        if not vp1.get("errors"):
            errors.append("VP1 canonical-family autodiscovery failed")
        audit["canonical_registry"] = {}
        return errors

    vp2_double = audit_vp2_double_family_autodiscovery(rows)
    if not vp2_double.get("audit_pass"):
        errors.extend(str(item) for item in vp2_double.get("errors", []))
        if not vp2_double.get("errors"):
            errors.append("VP2/VP22 canonical-family autodiscovery failed")
        audit["canonical_registry"] = {}
        return errors

    lbl = audit_lbl_family_autodiscovery(rows)
    if not lbl.get("audit_pass"):
        errors.extend(str(item) for item in lbl.get("errors", []))
        if not lbl.get("errors"):
            errors.append("LBL canonical-family autodiscovery failed")
        audit["canonical_registry"] = {}
        return errors

    quenched_registry = _apply_auto_records(
        auto=quenched, records=records, errors=errors, q01_special=True
    )
    vp1_registry = _apply_auto_records(
        auto=vp1, records=records, errors=errors, q01_special=False
    )
    vp2_double_registry = _apply_auto_records(
        auto=vp2_double, records=records, errors=errors, q01_special=False
    )
    lbl_registry = _apply_auto_records(
        auto=lbl, records=records, errors=errors, q01_special=False
    )

    counts = Counter(str(rec.get("classification_status")) for rec in records)
    audit["classification_status_counts"] = dict(sorted(counts.items()))
    audit["confirmed_canonical_mapping_count"] = counts.get("confirmed", 0)
    audit["classification_complete"] = counts.get("confirmed", 0) == len(records)

    out_registry: dict[str, Any] = {}
    for family_id in quenched.get("family_order", []):
        entry = dict(quenched_registry[family_id])
        entry.pop("canonical_propagators", None)
        entry["master_basis_id"] = _master_basis_id(family_id)
        out_registry[family_id] = entry
    for raw_registry in (vp1_registry, vp2_double_registry, lbl_registry):
        for family_id, raw in raw_registry.items():
            entry = dict(raw)
            entry.pop("canonical_propagators", None)
            entry["master_basis_id"] = _master_basis_id(family_id)
            out_registry[family_id] = entry
    for family_id, entry in out_registry.items():
        entry.update(_basis_review(family_id))
    audit["canonical_registry"] = out_registry

    audit["quenched_autodiscovery"] = {
        "audit_pass": bool(quenched.get("audit_pass")),
        "transform_scope": quenched.get("transform_scope"),
        "quenched_diagram_count": quenched.get("quenched_diagram_count"),
        "confirmed_quenched_count": quenched.get("confirmed_quenched_count"),
        "unresolved_quenched_count": quenched.get("unresolved_quenched_count"),
        "canonical_family_count": quenched.get("canonical_family_count"),
        "family_order": list(quenched.get("family_order", [])),
    }
    audit["vp1_autodiscovery"] = {
        "audit_pass": bool(vp1.get("audit_pass")),
        "transform_scope": vp1.get("transform_scope"),
        "vp1_diagram_count": vp1.get("vp1_diagram_count"),
        "confirmed_vp1_count": vp1.get("confirmed_vp1_count"),
        "unresolved_vp1_count": vp1.get("unresolved_vp1_count"),
        "canonical_family_count": vp1.get("canonical_family_count"),
    }
    audit["vp2_double_autodiscovery"] = {
        "audit_pass": bool(vp2_double.get("audit_pass")),
        "transform_scope": vp2_double.get("transform_scope"),
        "diagram_count": vp2_double.get("diagram_count"),
        "confirmed_count": vp2_double.get("confirmed_count"),
        "unresolved_count": vp2_double.get("unresolved_count"),
        "canonical_family_count": vp2_double.get("canonical_family_count"),
        "formula_source": vp2_double.get("formula_source"),
    }
    audit["lbl_autodiscovery"] = {
        "audit_pass": bool(lbl.get("audit_pass")),
        "transform_scope": lbl.get("transform_scope"),
        "diagram_count": lbl.get("diagram_count"),
        "confirmed_count": lbl.get("confirmed_count"),
        "unresolved_count": lbl.get("unresolved_count"),
        "canonical_family_count": lbl.get("canonical_family_count"),
        "formula_source": lbl.get("formula_source"),
    }
    return errors

