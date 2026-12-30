"""Fresh Q01 coefficient synthesis from pinned native and FORM inputs.

Native QQ(d,m,z) arithmetic only; historical coefficient strings never used
as algebra. Separate modular evaluation of the uncombined source graph checks
each exact chunk and final row. No new trace/IBP solve or archive promotion.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import sys
import re
import time

import sympy as sp
from sympy.external.gmpy import GROUND_TYPES

from examples import three_loop_coefficient_inventory as inv
from examples import three_loop_q01_coefficient_archive as archive

ROOT = inv.ROOT
NAMES = ("d", "m", "z")
SYMBOLS = sp.symbols(" ".join(NAMES))
FIELD = sp.QQ.frac_field(*SYMBOLS)
# Distinct primes and generic finite-q/m points; singularity fails closed.
POINTS = ((1000003, 17, 3, 7), (1000033, 19, 5, 11), (1000037, 23, 7, 13))
CHUNK = 32
require = inv.require


def digest(obj):
    return inv.sha(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())


def modular_evaluator(point):
    p, *values = point
    env = dict(zip(SYMBOLS, values))

    @lru_cache(maxsize=32768)
    def ev(expr):
        if expr.is_Rational:
            return int(expr.p) * pow(int(expr.q), -1, p) % p
        if expr in env:
            return env[expr] % p
        if expr.is_Add:
            return sum(ev(a) for a in expr.args) % p
        if expr.is_Mul:
            ans = 1
            for a in expr.args:
                ans = ans * ev(a) % p
            return ans
        if expr.is_Pow and expr.exp.is_Integer:
            return pow(ev(expr.base), int(expr.exp), p)
        raise ValueError(f"unsupported modular expression: {str(expr)[:120]}")
    return ev


def encode(value):
    return {"numerator": [[list(k), str(v)] for k, v in value.numer.terms()],
            "denominator": [[list(k), str(v)] for k, v in value.denom.terms()]}


def decode(obj):
    def poly(terms):
        data = {}
        for key, value in terms:
            require(len(key) == len(NAMES) and all(type(x) is int and x >= 0 for x in key),
                    "invalid checkpoint exponents")
            key = tuple(key)
            require(key not in data, "duplicate checkpoint monomial")
            require(isinstance(value, str) and re.fullmatch(r"-?\d+(?:/\d+)?", value),
                    "invalid checkpoint rational scalar")
            n, _, d = value.partition("/")
            data[key] = sp.QQ(int(n), int(d or "1"))
            require(data[key] != 0, "explicit zero checkpoint monomial")
        return FIELD.field.ring.from_dict(data)
    a, b = poly(obj["numerator"]), poly(obj["denominator"])
    require(bool(b), "zero checkpoint denominator")
    value = FIELD.field.new(a, b)
    require(encode(value) == obj, "noncanonical checkpoint expression")
    return value


def field_mod(value, point):
    p, *xs = point
    def eval_poly(poly):
        total = 0
        for k, c in poly.terms():
            term = int(c.numerator) * pow(int(c.denominator), -1, p) % p
            for x, n in zip(xs, k):
                term = term * pow(x, n, p) % p
            total += term
        return total % p
    return eval_poly(value.numer) * pow(eval_poly(value.denom), -1, p) % p


def check_mod(value, residues):
    require([field_mod(value, p) for p in POINTS] == list(residues),
            "exact field value disagrees with independent modular source evaluation")


def pairwise_sum(values):
    work = list(values)
    if not work:
        return FIELD.zero
    while len(work) > 1:
        work = [work[i] + work[i+1] if i+1 < len(work) else work[i]
                for i in range(0, len(work), 2)]
    return work[0]


def atomic_json(path, obj):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
        f.flush()
        import os
        os.fsync(f.fileno())
    tmp.replace(path)


def checkpoint(path, identity, residues, compute):
    if path.exists():
        payload = inv.read_json(path)
        require(payload["identity"] == identity and payload["residues"] == list(residues)
                and payload["sha256"] == digest(payload["value"]), "checkpoint identity/digest mismatch")
        value = decode(payload["value"])
        check_mod(value, residues)
        return value, True
    value = compute()
    check_mod(value, residues)
    obj = encode(value)
    atomic_json(path, {"identity": identity, "residues": list(residues),
                       "value": obj, "sha256": digest(obj)})
    return value, False


def resolve_numeric(masters, rules, zeros, ev, prime):
    """Independent modular traversal, not evaluation of combined exact R."""
    active = set()

    @lru_cache(maxsize=None)
    def get(key):
        if key in masters:
            return {key: 1}
        if key in zeros:
            return {}
        require(key in rules and key not in active, "missing/cyclic numerical rule")
        active.add(key)
        out = defaultdict(int)
        for coeff, child in rules[key]:
            c = ev(coeff)
            for master, v in get(child).items():
                out[master] = (out[master] + c*v) % prime
        active.remove(key)
        return dict(out)
    return get


def main():
    # Lazy imports allow arithmetic tests without the host native artifacts.
    from examples import three_loop_q01_projected_amplitude_master_coefficients as q01
    from three_loop import master_coefficient_api as api
    from three_loop.kira_isp_bridge import expand_qedcalc_integral_to_kira
    families, _, definitions, catalogue, manifest = inv.load_scope(ROOT)
    audit = archive.verify_current_inputs(ROOT, catalogue, definitions)
    files = audit["files"]
    c = next(c for c in catalogue["families"] if c["family"] == archive.FAMILY)
    keys = [inv.parse_key(x, archive.FAMILY) for x in c["masters"]]
    masters = set(keys)
    formal = next(r for r in manifest["files"] if r["diagram_id"] == "Q01")
    topology = next(r for r in inv.read_json(ROOT / inv.TOPOLOGIES)["diagrams"] if r["id"] == "Q01")
    input_rec = inv.check_input(ROOT, formal, topology)
    require(input_rec["status"] == "MATCH", "formal source mismatch")
    # Bind all relevant source modules, including transitive project helpers.
    code_paths = sorted(set((ROOT / "three_loop").rglob("*.py")) |
                        {Path(__file__), Path(archive.__file__), Path(inv.__file__),
                         Path(q01.__file__), ROOT / "examples/three_loop_q01_saved_projected_amplitude_probe.py"})
    signature = {"source_files": files, "receipt": archive.RECEIPT_SHA,
                 "basis": families[archive.FAMILY], "formal_input": input_rec,
                 "code": {p.relative_to(ROOT).as_posix(): inv.sha(p.read_bytes()) for p in code_paths},
                 "sympy": sp.__version__, "ground_types": GROUND_TYPES,
                 "python": sys.version, "points": POINTS, "chunk": CHUNK,
                 "symbols": NAMES}
    fingerprint = digest(signature)
    out = ROOT / "output/three_loop_q01_exact_replay" / fingerprint
    out.mkdir(parents=True, exist_ok=True)
    print("Q01_REPLAY_START", json.dumps({"fingerprint": fingerprint, "ground_types": GROUND_TYPES,
          "checkpoint": str(out), "symbols": NAMES}), flush=True)
    require(q01.SOURCE == ROOT / files["native"]["path"], "native path mismatch")
    print("Q01_REPLAY_LOADING_NATIVE", flush=True)
    projected = q01._load_projected_terms()
    require(len(projected) == 910, "native910 mismatch")
    exact944 = q01._load_family_file(ROOT / files["targets944"]["path"], 944)
    require(set().union(*(coeff.free_symbols for _,coeff,_ in projected)) == set(SYMBOLS),
            "unexpected source coefficient symbols")
    bridge = defaultdict(list)
    for key, coeff, _ in projected:
        for term in expand_qedcalc_integral_to_kira(key).terms:
            bridge[term.kira_indices].append(coeff * term.coefficient)
    require(set(bridge) == exact944, "bridge exact944 mismatch")
    bridge_count = sum(map(len, bridge.values()))
    require(bridge_count == 2566, "bridge expanded term count changed")
    print("Q01_REPLAY_LOADING_FORM", flush=True)
    actual, rules, zeros = api.load_reduction_graph(ROOT / files["form"]["path"],
                         ROOT / files["masters_final"]["path"], archive.FAMILY)
    require(actual == masters and len(rules) == 874 and len(zeros) == 37, "saved reduction scope mismatch")
    resolve, missing = api.make_resolver(actual, rules, zeros, archive.FAMILY)
    per_master = defaultdict(list)
    print("Q01_REPLAY_GRAPH_INPUT", json.dumps({"native":len(projected),"targets":len(bridge),
          "bridge_terms":bridge_count,"masters":len(actual)}), flush=True)
    # Independent finite-field source sums, with the individual bridge terms.
    numeric = []
    for point in POINTS:
        ev = modular_evaluator(point)
        p = point[0]
        get = resolve_numeric(actual, rules, zeros, ev, p)
        amps = {key: sum(ev(a) for a in exprs) % p for key, exprs in bridge.items()}
        numeric.append({key: {m: amps[key]*v % p for m,v in get(key).items()} for key in sorted(bridge)})
        print("Q01_REPLAY_MODULAR_POINT_READY", json.dumps({"point":point}), flush=True)
    del get, ev
    for key in sorted(bridge):
        r = resolve(key)
        require(r is not None and set(r) <= masters, "unresolved or nonbasis exact target")
        for m, coeff in sorted(r.items()):
            per_master[m].append((key, coeff))
    require(not missing, "unresolved exact targets")
    # Ensure numerical supports have no omitted nonzero coordinate.
    for mod in numeric:
        for key, coeffs in mod.items():
            require(all(not v or m in resolve(key) for m,v in coeffs.items()), "numeric/exact support mismatch")
    del resolve, rules, zeros, projected
    print("Q01_REPLAY_GRAPH_READY", json.dumps({"masters_with_contributions":len(per_master),
          "target_master_pairs":sum(map(len,per_master.values()))}), flush=True)

    @lru_cache(maxsize=1024)
    def amplitude(key):
        return pairwise_sum(FIELD.from_sympy(a) for a in bridge[key])

    rows = []
    for i, key in enumerate(keys, 1):
        parts = per_master.get(key, [])
        chunks = []
        for start in range(0, len(parts), CHUNK):
            group = parts[start:start+CHUNK]
            residues = [sum(mod[t].get(key, 0) for t,_ in group) % p[0]
                        for mod,p in zip(numeric,POINTS)]
            ident = {"fingerprint":fingerprint,"master":i,"indices":list(key),
                     "start":start,"targets":[list(t) for t,_ in group]}
            t0 = time.monotonic()
            val, resumed = checkpoint(out / f"m{i:02}_chunk{start:04}.json", ident, residues,
                lambda: pairwise_sum(amplitude(t)*FIELD.from_sympy(r) for t,r in group))
            chunks.append(val)
            print("Q01_REPLAY_CHUNK", json.dumps({"master":i,"start":start,"total":len(parts),
                  "resumed":resumed,"elapsed_s":round(time.monotonic()-t0,3)}), flush=True)
        total_residues = [sum(mod[t].get(key,0) for t in bridge) % p[0] for mod,p in zip(numeric,POINTS)]
        ident = {"fingerprint":fingerprint,"master":i,"indices":list(key),"final":True}
        value, resumed = checkpoint(out / f"m{i:02}_final.json", ident, total_residues,
                                     lambda: pairwise_sum(chunks))
        rows.append({"master_number":i,"indices":list(key),"nonzero":bool(value),
                     "target_master_pairs":len(parts),"modular_residues":total_residues,
                     "rational":encode(value)})
        print("Q01_REPLAY_MASTER", json.dumps({"done":i,"total":60,"resumed":resumed,
              "numerator_terms":len(value.numer),"denominator_terms":len(value.denom)}), flush=True)
    for rec in files.values():
        require(inv.sha(inv.read_bytes(ROOT/rec["path"])) == rec["sha256"], "historical input changed")
    payload = {"status":"Q01_FRESH_EXACT_REPLAY_MODULAR_CHECKED_PENDING_INDEPENDENT_EXACT_AUDIT",
               "signature":signature,"fingerprint":fingerprint,"native_terms":910,
               "canonical_targets":944,"bridge_terms":bridge_count,"coefficient_count":len(rows),
               "nonzero_count":sum(r["nonzero"] for r in rows),"coefficient_field":"QQ(d,m,z)",
               "historical_coefficients_used":False,"independent_exact_audit":False,
               "registry_promoted":False,"overall_physical_prefactor":None,"coefficients":rows}
    path = out / "Q01_replay.json"
    atomic_json(path,payload)
    print(payload["status"], json.dumps({"count":len(rows),"nonzero":payload["nonzero_count"],
          "sha256":inv.sha(path.read_bytes()),"report":str(path)}), flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--guard", action="store_true")
    parser.add_argument("--hours", type=int, choices=(2,12,24), default=2)
    args = parser.parse_args()
    if args.guard:
        from examples.three_loop_stage5_vp05_native_resource_guard import supervise
        sys.exit(supervise([sys.executable, "-u", "-m", "examples.three_loop_q01_exact_replay"],
                           args.hours*3600, ROOT))
    main()
