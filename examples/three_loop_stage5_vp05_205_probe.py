"""Small sector 205 exact IBP inventory and two modular diagnostics only."""
from collections import Counter
from functools import lru_cache
import json
import subprocess
import sys
import time

from examples.three_loop_stage5_vp05_203_independent_audit import (
    F, decode, encode, project, mod_value, require, file_hash,
)

STATUS = "VP05_205_IBP_PROBE_NOT_RETENTION"
LINK_SHA = "c2ebae29e10e8ea41b3b7cc3ea2d413014d4ef9567180a75170da26731768c34"
CANDIDATE = (1,0,1,1,0,0,1,1,0,0,0,0)


def sector(k):
    return sum(1 << i for i, x in enumerate(k) if x > 0)


def screen(rows, targets, masters, point):
    """Eliminate nuisance columns first. Never pivot on a candidate."""
    p, d, z = point
    pivots = {}
    relations = []
    def reduce_row(row):
        while row.keys() - masters:
            k = min(row.keys() - masters, key=lambda x: (x in targets, x))
            if k not in pivots:
                break
            c = row[k]
            for j, v in pivots[k].items():
                q = (row.get(j, 0) - c*v) % p
                if q:
                    row[j] = q
                else:
                    row.pop(j, None)
        return row

    for raw in rows:
        row = reduce_row({k:q for k,v in raw.items() if (q := mod_value(v, point))})
        if row.keys() - masters:
            k = min(row.keys() - masters, key=lambda x: (x in targets, x))
            inv = pow(row[k], -1, p)
            pivots[k] = {j:v*inv % p for j,v in row.items()}
        elif row:
            relations.append(sorted(row.items()))
    forms = []
    for k in sorted(targets - masters):
        row = reduce_row({k:1})
        forms.append(dict(target=k, remainder=sorted(row.items()),
                          candidate_only=row.keys() <= masters))
    return dict(prime=p, d=d, z=z, nonmaster_pivots=len(pivots),
                candidate_relations=relations, targets=forms,
                candidate_only_count=sum(x["candidate_only"] for x in forms))


def lower_map(masters, rules, dynamic, used):
    @lru_cache(None)
    def normal(k):
        identity = {k:F.one}
        if k in masters or sector(k) == 205:
            return identity
        require(sector(k) & 205 == sector(k), "Unexpected IBP sector")
        if k in rules:
            tag, out = "parent", rules[k]
        else:
            tag, out = dynamic(k)
        if out is None:
            tag, out = "unresolved", identity
        used[k] = (tag, out)
        return out
    return normal


def geometry(props, jr):
    b, m, sp = jr.b, jr.m, jr.sp
    momenta = [b.f.a.momentum(x) for x in props]
    matrix = sp.Matrix([[v.coeff(x) for x in m.old.MOM[:3]] for v in momenta])
    masses = [x.mass for x in props]
    reducers = {}
    def dynamic(k):
        sec = sector(k)
        tag = jr.joint.classify(matrix, masses, sec)
        if tag == "zero":
            return tag, {}
        if (tag != "factorized" or sum(max(-x,0) for x in k) > b.f.MAX_DEGREE
                or sum(max(x-1,0) for x in k) > b.f.MAX_DOTS):
            return tag, None
        if sec not in reducers:
            active = [i for i in range(12) if sec & (1 << i)]
            if len(active) != 3 or abs(matrix[active,:].det()) != 1:
                return tag, None
            rd = b.f.Reducer(props, sec, float("inf"))
            b.a.begin_seed(rd)
            require(rd.reduce(b.f.scalar(sec)) == 1, "Scalar normalization")
            reducers[sec] = rd
        rd = reducers[sec]
        b.a.begin_seed(rd)
        v = F.from_sympy(sp.cancel(rd.reduce(k)))
        return tag, {m.MASTER:v} if v else {}
    return dynamic


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr

    if sys.platform == "win32":
        check = subprocess.run(["wsl.exe", "--", "pgrep", "-x", "kira"],
                               capture_output=True, timeout=30)
        require(check.returncode == 1 and not check.stdout and not check.stderr,
                "Check WSL kira processes before running")
    w.j.check_host()
    path = link.ROOT/"vp05_stage5_closure_target_linkage"/"report_1798403418763058600.json"
    data = link.load_pin(path, LINK_SHA)
    pins = dict(data["evidence"])
    pins[str(path)] = LINK_SHA
    w.b.r.check_pins(pins)
    manifest = link.load_pin(link.MANIFEST, link.MANIFEST_SHA)
    masters = link.keys(manifest["candidate_masters"])
    union = link.keys([x["target"] for x in data["targets"]])
    targets = {k for k in union if sector(k) == 205}
    require(data["status"] == link.STATUS and len(union) == 530 and len(masters) == 63
            and len(targets) == 9 and targets & masters == {CANDIDATE}, "Target scope")
    parent = link.load_pin(link.PARENT, link.PARENT_SHA)
    rules = {link.key(k):decode(v) for k,v in parent["integrated_rules"]}
    require(len(rules) == len(parent["integrated_rules"]) == 139, "Parent inventory")
    props = w.a.old.build_family_spec("VP05_full").propagators
    kernel = w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel) == w.a.f.e.b.c.PIN, "Kernel")
    used, rows, sources = {}, [], []
    normal = lower_map(masters, rules, geometry(props, jr), used)
    for i,k in enumerate(sorted(targets), 1):
        print("VP05_205_SEED", i, "/", len(targets), k, flush=True)
        for ij in sorted(kernel):
            raw = w.f.p.q.exact_row(k, kernel[ij], *ij)
            raw = {j:F.from_sympy(w.sp.sympify(v)) for j,v in raw.items() if v != 0}
            row = project(raw, normal)
            rows.append(row)
            sources.append(dict(seed=k, derivative=ij, raw=encode(raw), reduced=encode(row)))
    rest = sorted({j for row in rows for j in row if j not in masters and sector(j) != 205})
    screens = [screen(rows, targets, masters, pt) for pt in ((1000003,7,17),(1000033,11,19))]
    counts = dict(seeds=len(targets), rows=len(rows), lower_usage=Counter(t for t,_ in used.values()),
                  remaining_lower_by_sector=Counter(map(sector,rest)),
                  sampled_candidate_only=[s["candidate_only_count"] for s in screens],
                  sampled_relations=[len(s["candidate_relations"]) for s in screens])
    w.b.r.check_pins(pins)
    w.j.check_host()
    dest = link.ROOT/"vp05_stage5_205_probe"
    dest.mkdir(exist_ok=True)
    result = dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result, dict(status=STATUS, counts=counts, sources=sources,
        substitutions=[dict(key=k, kind=t, terms=encode(v)) for k,(t,v) in sorted(used.items())],
        remaining_lower=rest, screens=screens, evidence=pins, code_sha256=file_hash(__file__),
        production_inserted=False, full_closure_proven=False, promotion_ready=False))
    print(STATUS, json.dumps(dict(counts, path=str(result))), flush=True)


if __name__ == "__main__":
    run()
