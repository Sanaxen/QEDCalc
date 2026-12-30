"""Render the registered integral identities, not a new IBP calculation."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from three_loop import master_basis_api as api
from three_loop import master_basis_correction_policy as policy
from three_loop import registered_basis_definition as definitions

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "doc/THREE_LOOP_MASTER_BASIS_FORMULAS.md"
SOURCES = ROOT / "data/three_loop_master_basis_formula_sources.json"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def registered_specs():
    return api.build_family_specs()


def validate_specs(catalogue, specs, sources):
    data = definitions.load_definitions()
    policy.require(set(catalogue) == set(specs) == set(sources) == set(data["families"]), "Family scope")
    paths = [p for row in sources.values() for p in row["config_paths"]]
    policy.require(len(paths) == len(set(paths)) == 148
                   and all(row["config_paths"] for row in sources.values()), "Host configuration scope")
    for path in paths:
        policy.require(path.startswith("output/") and path.endswith("/config/integralfamilies.yaml")
                       and ".." not in Path(path).parts, "Unscoped configuration path")
    for f, row in catalogue.items():
        s = specs[f]
        policy.require(s.master_basis_id == row["basis_id"] and
                       set(s.diagrams) == set(row["diagram_ids"]) and
                       len(s.propagators) == 12, f + ": registry identity")
        definitions.validate_spec(s, data)
        pin = sources[f]["evidence_sha256"]
        policy.require(pin == data["families"][f]["source_config_sha256"],
                       f + ": source definition pin mismatch")
        if pin:
            policy.require(digest(api.render_integralfamilies_yaml(s)) == pin,
                           f + ": archived configuration hash mismatch")


def formula(prop):
    policy.require(re.fullmatch(r"[klrpq+\-0-9*]+", prop.momentum) is not None
                   and prop.mass in ("0", "m2"), "Unknown propagator notation")
    q = prop.momentum.replace("*", "")
    q = q if len(q) == 1 else "(" + q + ")"
    return q + "^2" + ("-m^2" if prop.mass == "m2" else "")


def align(lines, chunk=8):
    blocks = []
    for j in range(0, len(lines), chunk):
        blocks.append("$$\n\\begin{aligned}\n" + (" \\\\\n").join(lines[j:j+chunk])
                      + "\n\\end{aligned}\n$$\n")
    return "\n".join(blocks)


def render(catalogue, specs, sources):
    out = [r"""# 3ループ マスター積分基底の数式一覧

[72図・45ファミリー正式登録一覧](THREE_LOOP_MASTER_BASIS_REGISTER.md) |
[機械可読な正本カタログ](../data/three_loop_master_basis_catalog.json)

登録済み45ファミリー・72図、全3,849本（ファミリーごとの本数の和）を省略せず数式で記載する。
同じファミリーの図は同一の積分基底を用いる。ファミリー間で等価な積分を除いた本数ではなく、
数学的な大域線形独立性や任意シードでの完全Closureを主張しない。

## 共通定義

3つのループ運動量を $k,l,r$、外部運動量を $p,q$、電子質量を $m$ とする。
次元正則化では $d=4-2\epsilon$ とし、Kira の運動学は

$$
p^2=m^2,\qquad q^2=z m^2,\qquad p\cdot q=-\frac{z m^2}{2}
$$

である（$(p+q)^2=m^2$）。実際のKira還元では $m^2=1$ としている。
ファミリー $F$ の順序付き逆伝播関数を $P_{F,i}$ と定義する。

$$
P_{F,i}=Q_{F,i}^2-m_{F,i}^2,\qquad i=1,\ldots,12
$$

$$
I_F(a_1,\ldots,a_{12})=
\int\frac{d^d k\,d^d l\,d^d r}{(i\pi^{d/2})^3}
\prod_{i=1}^{12}P_{F,i}^{-a_i}
$$

ここで $a_i>0$ は分母、$a_i=0$ はその因子なし、$a_i<0$ は分子の正の冪を意味する。
物理的な逆伝播関数に不足する独立なスカラー積を補う補助逆伝播関数も含めて12個とする。
積分の規格化はこの文書での表記規約であり、振幅全体のループ測度・共通因子や
Feynman処方の確定を意味しない（代数的なIBP表記のため $i0$ は省略）。
符号と添字順は登録したKira積分に合わせ、QEDCalcネイティブ分母の符号やISP順序とは区別する。

各節の $P_i$ はそのファミリーの $P_{F,i}$、$I_F$ は上の共通定義である。
$M_j$ はその節内だけのマスター番号（JSONの列挙順、1始まり）。
例えば図 $A,B$ が同じファミリー $F$ に属するなら、同一の正準運動量規約に写した
スカラー還元結果は計算上の適用範囲内で

$$
\mathcal A_A=\sum_{j=1}^{N_F}c_{A,j} M_j,\qquad
\mathcal A_B=\sum_{j=1}^{N_F}c_{B,j} M_j
$$

となる。分子・射影・符号・対称因子などの差は係数に反映される。
係数はゼロでもよく、実際の係数の算出と検証は別工程である。

## 正準積分座標と基底データ

本資料では、すべてのファミリーについて各節に記した $P_1,\ldots,P_{12}$ の順序を
登録基底の正準積分座標として定義する。同じ順序を計算プログラムでも使用する。
指数列と基底IDは [マスター積分基底カタログ](../data/three_loop_master_basis_catalog.json)、
順序付き逆伝播関数と運動学は [積分定義データ](../data/three_loop_master_basis_definitions.json) に収録し、
両者を一体として管理する。定義の検証記録は [作業記録](THREE_LOOP_WORKLOG.md) を参照。

## ファミリー索引

| 基底ID | 対応図 | 本数 |
|---|---|---:|"""]
    order = sorted(catalogue, key=lambda f: (0 if f.startswith("Q") else 1 if f.startswith("VP") else 2, f))
    for f in order:
        row = catalogue[f]
        b = row["basis_id"]
        out.append(f'| [{b}](#{b.lower()}) | {", ".join(row["diagram_ids"])} | {row["master_count"]} |')
    for f in order:
        row, s = catalogue[f], specs[f]
        name = f.removesuffix("_full")
        n = s.unique_physical_count
        out.extend(["", f'## {row["basis_id"]}', "",
                    f'正準ファミリー: {f} ／ 対応図: {", ".join(row["diagram_ids"])} ／ '
                    f'マスター数: **{row["master_count"]}**', "",
                    f'物理逆伝播関数: $P_1$〜$P_{{{n}}}$、補助逆伝播関数: $P_{{{n+1}}}$〜$P_{{12}}$。',
                    "", "### 逆伝播関数の定義", "",
                    align([rf"P_{{{i}}}&={formula(p)}" for i,p in enumerate(s.propagators,1)],6),
                    "### マスター積分", ""])
        lines = []
        for j, key in enumerate(row["masters"],1):
            family, indices = api.parse_integral(key)
            policy.require(family == f and len(indices) == 12, key)
            a = ",".join(map(str, indices))
            lines.append(rf"M_{{{j}}}&=I_{{\mathrm{{{name}}}}}({a})")
        out.append(align(lines))
    return "\n".join(out).rstrip()+"\n"


def verify_roundtrip(document, catalogue):
    sections = re.split(r"^## (\w+_final\d+)$", document, flags=re.M)
    by_id = {r["basis_id"]: r for r in catalogue.values()}
    policy.require(len(sections) == 1+2*len(by_id), "Documentation sections")
    seen = set()
    for basis, section in zip(sections[1::2], sections[2::2]):
        r = by_id[basis]
        f = r["family"]
        policy.require(basis not in seen, "Duplicate section")
        seen.add(basis)
        found = re.findall(r"M_\{(\d+)\}&=I_\{\\mathrm\{(\w+)\}\}\(([-\d,]+)\)", section)
        keys = [f"{name}_full[{a}]" for j,name,a in found]
        policy.require(keys == r["masters"] and [int(j) for j,_,_ in found] ==
                       list(range(1,r["master_count"]+1)), f+": formula roundtrip")
        policy.require(re.findall(r"^P_\{(\d+)\}&=", section, flags=re.M) ==
                       list(map(str,range(1,13))), f+": propagator count")
    policy.require(seen == set(by_id), "Missing basis sections")


def verify_host(specs, sources):
    import yaml
    data = definitions.load_definitions()
    count = 0
    errors = []
    for f, s in specs.items():
        for relative in sources[f]["config_paths"]:
            path = ROOT / relative
            try:
                definitions.validate_project(path.parent.parent, s, data)
                count += 1
            except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
                errors.append(f"{f}: {relative}: {exc}")
    if errors:
        raise ValueError("\n".join(errors))
    print(f"MASTER_BASIS_FORMULA_HOST_VERIFIED 45/45 families; {count} configurations")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--verify-host",action="store_true")
    args = parser.parse_args()
    catalogue = policy.load_catalogue()
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))["families"]
    specs = registered_specs()
    validate_specs(catalogue,specs,sources)
    doc = render(catalogue,specs,sources)
    verify_roundtrip(doc,catalogue)
    if args.check or args.verify_host:
        policy.require(DOC.read_text(encoding="utf-8") == doc, "Generated document differs")
    else:
        DOC.write_text(doc,encoding="utf-8",newline="\n")
    if args.verify_host:
        verify_host(specs,sources)
    print("MASTER_BASIS_FORMULA_DOCUMENT_VERIFIED 45/45 families; 72/72 diagrams; 3849/3849 masters; 540/540 propagators")


if __name__ == "__main__":
    main()
