"""Independent exact Q01 coefficient check by polynomial denominator clearing.

Read the pinned fresh replay and source artifacts. Rebuild raw native->Kira
contributions and traverse each saved FORM path independently of the replay
resolver. No replay chunk, rational sum, or historical coefficient is reused.
Verify N_claimed * D_common == D_claimed * N_source in QQ[d,m,z].
The source parsers and coordinate bridge are shared, not an independent IBP
identity or projection proof.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import sys
import time

from examples import three_loop_q01_exact_replay as replay
from examples import three_loop_q01_coefficient_archive as archive
from examples import three_loop_coefficient_inventory as inv

ROOT = inv.ROOT
RING = replay.FIELD.field.ring
require = inv.require
REPORT_PATH = "output/three_loop_q01_exact_replay/8471440d5dfa16c9dc9294fc15702f5f3f26478318b0ad025a2b1897fca204d8/Q01_replay.json"
REPORT_SHA = "d25231716c601975a094b4bb50e440cfa3357ef83a08a17c4f28ef67651b733e"
EXPECTED_STATUS = "Q01_FRESH_EXACT_REPLAY_MODULAR_CHECKED_PENDING_INDEPENDENT_EXACT_AUDIT"


def verify_report(payload, keys, basis, files):
    require(payload["status"] == EXPECTED_STATUS and not payload["registry_promoted"]
            and not payload["independent_exact_audit"] and not payload["historical_coefficients_used"],
            "replay status mismatch")
    s = payload["signature"]
    require(replay.digest(s) == payload["fingerprint"] and s["basis"] == basis
            and s["source_files"] == files and s["receipt"] == archive.RECEIPT_SHA
            and s["symbols"] == list(replay.NAMES)
            and s["points"] == [list(p) for p in replay.POINTS],
            "replay provenance mismatch")
    require(payload["native_terms"] == 910 and payload["canonical_targets"] == 944
            and payload["bridge_terms"] == 2566 and payload["coefficient_count"] == 60
            and payload["coefficient_field"] == "QQ(d,m,z)"
            and payload["overall_physical_prefactor"] is None
            and len(payload["coefficients"]) == len(keys) == 60, "replay scope mismatch")
    out = []
    for i, (row, key) in enumerate(zip(payload["coefficients"], keys), 1):
        require(row["master_number"] == i and inv.tuple12(row["indices"]) == key,
                "replay master order mismatch")
        value = replay.decode(row["rational"])
        require(bool(value) == row["nonzero"], "replay zero flag mismatch")
        replay.check_mod(value, row["modular_residues"])
        out.append(value)
    require(sum(map(bool, out)) == payload["nonzero_count"], "replay nonzero count mismatch")
    return out


def path_resolver(masters, rules, zeros):
    """Return the individual source coefficient factors along every path."""
    active = set()

    @lru_cache(maxsize=None)
    def paths(key):
        if key in masters:
            return ((key, ()),)
        if key in zeros:
            return ()
        require(key in rules and key not in active, "unresolved or cyclic source rule")
        active.add(key)
        try:
            return tuple((master, (coeff,) + rest)
                         for coeff, child in rules[key]
                         for master, rest in paths(child))
        finally:
            active.remove(key)
    return paths


@lru_cache(maxsize=8192)
def primitive(expr):
    value = replay.FIELD.from_sympy(expr)
    return value.numer, value.denom


def raw_product(factors):
    """Multiply numerator and denominator separately (no fraction addition)."""
    n, d = RING.one, RING.one
    for factor in factors:
        a, b = primitive(factor)
        n, d = n*a, d*b
    return n, d


def poly_digest(poly):
    return replay.digest([[list(k), str(v)] for k, v in poly.terms()])


def clear_and_compare(terms, claimed):
    """An exact identity, with a source-derived common denominator."""
    groups = {}
    count = 0
    for n, d in terms:
        require(bool(d), "source denominator is zero")
        count += 1
        if n:
            groups[d] = groups.get(d, RING.zero) + n
    groups = {d:n for d,n in groups.items() if n}
    common = RING.one
    # Monic polynomial LCM; exquo below fails unless every denominator divides.
    for d in sorted(groups, key=lambda x: (len(x), max(sum(k) for k in x))):
        if common.rem(d):
            common = common.lcm(d)
    source_n = RING.zero
    for d,n in groups.items():
        source_n += n*common.exquo(d)
    lhs = source_n*claimed.denom
    rhs = claimed.numer*common
    require(lhs == rhs, "independent exact denominator-cleared identity mismatch")
    return {"raw_terms":count, "denominator_groups":len(groups),
            "common_denominator_terms":len(common), "source_numerator_terms":len(source_n),
            "common_denominator_sha256":poly_digest(common),
            "source_numerator_sha256":poly_digest(source_n),
            "cross_product_sha256":poly_digest(lhs), "exact_equal":True}


def checked_receipt(path, identity, compute):
    if path.exists():
        record = inv.read_json(path)
        require(record["identity"] == identity and record["sha256"] == replay.digest(record["result"])
                and record["result"]["exact_equal"] is True, "audit checkpoint mismatch")
        return record["result"], True
    result = compute()
    require(result["exact_equal"] is True, "audit did not prove equality")
    replay.atomic_json(path, {"identity":identity,"result":result,"sha256":replay.digest(result)})
    return result, False


def main():
    from examples import three_loop_q01_projected_amplitude_master_coefficients as q01
    from three_loop import master_coefficient_api as api
    from three_loop.kira_isp_bridge import expand_qedcalc_integral_to_kira

    data = inv.read_bytes(ROOT / REPORT_PATH)
    require(inv.sha(data) == REPORT_SHA, "fresh replay report changed")
    payload = json.loads(data)
    families, _, definitions, catalogue, manifest = inv.load_scope(ROOT)
    audit = archive.verify_current_inputs(ROOT, catalogue, definitions)
    files = audit["files"]
    basis = families[archive.FAMILY]
    c = next(c for c in catalogue["families"] if c["family"] == archive.FAMILY)
    keys = [inv.parse_key(x, archive.FAMILY) for x in c["masters"]]
    claimed = verify_report(payload, keys, basis, files)
    for path, sha in payload["signature"]["code"].items():
        require(inv.sha((ROOT/path).read_bytes()) == sha, "replay code changed: " + path)
    formal = next(r for r in manifest["files"] if r["diagram_id"] == "Q01")
    topology = next(r for r in inv.read_json(ROOT / inv.TOPOLOGIES)["diagrams"] if r["id"] == "Q01")
    require(inv.check_input(ROOT, formal, topology) == payload["signature"]["formal_input"],
            "formal input differs")
    signature = {"replay_sha256":REPORT_SHA,"replay_fingerprint":payload["fingerprint"],
                 "audit_code":inv.sha(Path(__file__).read_bytes()),"source_files":files,
                 "basis":basis,"sympy":replay.sp.__version__,"ground_types":replay.GROUND_TYPES,
                 "python":sys.version}
    fp = replay.digest(signature)
    output = ROOT / "output/three_loop_q01_independent_coefficient_audit" / fp
    output.mkdir(parents=True, exist_ok=True)
    print("Q01_INDEPENDENT_AUDIT_START", json.dumps({"fingerprint":fp,"checkpoint":str(output)}), flush=True)
    require(q01.SOURCE == ROOT / files["native"]["path"], "source path mismatch")
    projected = q01._load_projected_terms()
    raw = defaultdict(list)
    for key, coeff, _ in projected:
        for term in expand_qedcalc_integral_to_kira(key).terms:
            # Unlike replay, keep the two independent input factors separate.
            raw[term.kira_indices].append((coeff, term.coefficient))
    expected = q01._load_family_file(ROOT / files["targets944"]["path"], 944)
    require(len(projected) == 910 and set(raw) == expected
            and sum(map(len,raw.values())) == 2566, "native bridge scope mismatch")
    masters, rules, zeros = api.load_reduction_graph(ROOT / files["form"]["path"],
                       ROOT / files["masters_final"]["path"], archive.FAMILY)
    require(masters == set(keys) and len(rules) == 874 and len(zeros) == 37,
            "saved FORM scope mismatch")
    paths = path_resolver(masters, rules, zeros)
    by_master = defaultdict(list)
    for target in sorted(raw):
        for master, factors in paths(target):
            require(master in masters, "nonbasis target")
            by_master[master].append((target, factors))
    print("Q01_INDEPENDENT_AUDIT_GRAPH_READY", json.dumps({"native":len(projected),
          "targets":len(raw),"paths":sum(map(len,by_master.values())),
          "raw_terms":sum(len(raw[t]) for items in by_master.values() for t,_ in items)}), flush=True)
    del paths, rules, zeros, projected
    rows = []
    for i,(key,value) in enumerate(zip(keys,claimed),1):
        items = by_master.get(key,[])
        def contributions():
            for target,factors in items:
                rn, rd = raw_product(factors)
                for af,bf in raw[target]:
                    an, ad = raw_product((af,bf))
                    yield an*rn, ad*rd
        ident = {"fingerprint":fp,"master_number":i,"indices":list(key),
                 "claim_sha256":replay.digest(payload["coefficients"][i-1]["rational"])}
        start = time.monotonic()
        result,resumed = checked_receipt(output/f"master_{i:02}.json",ident,
                                         lambda:clear_and_compare(contributions(),value))
        require(result["raw_terms"] == sum(len(raw[t]) for t,_ in items), "audit term count mismatch")
        rows.append({**ident,**result})
        print("Q01_INDEPENDENT_AUDIT_MASTER",json.dumps({"done":i,"total":60,
              "resumed":resumed,"elapsed_s":round(time.monotonic()-start,3),
              **{k:v for k,v in result.items() if not k.endswith("sha256")}}),flush=True)
    for rec in files.values():
        require(inv.sha(inv.read_bytes(ROOT/rec["path"])) == rec["sha256"], "input changed")
    require(inv.sha(inv.read_bytes(ROOT/REPORT_PATH)) == REPORT_SHA, "claim changed")
    report = {"status":"Q01_INDEPENDENT_EXACT_COEFFICIENT_AUDIT_PASS",
              "signature":signature,"fingerprint":fp,"exact_matches":len(rows),
              "shared_source_parsers_and_bridge":True,"independent_ibp_identity_proof":False,
              "overall_physical_prefactor":None,"registry_promoted":False,"rows":rows}
    path = output/"Q01_independent_audit.json"
    replay.atomic_json(path,report)
    print(report["status"],json.dumps({"exact_matches":len(rows),
          "sha256":inv.sha(path.read_bytes()),"report":str(path)}),flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--guard",action="store_true")
    parser.add_argument("--hours",type=int,choices=(2,12,24),default=2)
    args = parser.parse_args()
    if args.guard:
        from examples.three_loop_stage5_vp05_native_resource_guard import supervise
        sys.exit(supervise([sys.executable,"-u","-m","examples.three_loop_q01_independent_coefficient_audit"],
                           args.hours*3600,ROOT))
    main()
