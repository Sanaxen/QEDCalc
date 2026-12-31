"""Exact pre-IBP projected amplitude archive candidates, without a new trace.

Keep native (when available), aggregated canonical coefficients and the exact
bridge contributions separate from master coefficients. Source receipts and
bytes are embedded; no physical prefactor or official registration inferred.
"""
from __future__ import annotations

import argparse
import base64
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile

import sympy as sp
from examples import three_loop_coefficient_inventory as inv
from three_loop import exact_master_coefficient_api as core
from three_loop import exact_coefficient_archive as formula

ROOT=inv.ROOT
require=inv.require
STATUS="EXACT_PROJECTED_AMPLITUDE_ARCHIVE_CANDIDATE"
SUPPORTED=("Q01","Q41","Q08")
OUTPUT=Path("output/three_loop_projected_amplitude_archive_candidates")
REGISTRY=Path("data/three_loop_projected_amplitudes/index.json")


def source(root,path,expected=None):
    raw=inv.read_bytes(root/path)
    sha=inv.sha(raw)
    require(expected is None or sha==expected,"projection source hash mismatch: "+str(path))
    return {"path":Path(path).as_posix(),"sha256":sha,"bytes_base64":base64.b64encode(raw).decode("ascii")}


def formal_source(root,formal):
    record=source(root,formal["path"])
    normalized=source_bytes(record).decode("utf-8").replace("\r\n","\n").replace("\r","\n")
    require(inv.sha(normalized.encode("utf-8"))==formal["sha256"],"formal input text hash mismatch")
    return record


def source_bytes(record):
    b=base64.b64decode(record["bytes_base64"],validate=True)
    require(inv.sha(b)==record["sha256"],"embedded projection source digest mismatch")
    return b


def rows_from_pairs(field,pairs):
    rows=[]
    for key,expr in sorted(pairs,key=lambda x:x[0]):
        value=field.exact(expr)
        require(bool(value),"unexpected zero record in source projection")
        rows.append({"indices":list(inv.tuple12(key)),"rational":field.encode(value)})
    require(bool(rows) and len({tuple(r["indices"]) for r in rows})==len(rows),"duplicate or empty projection")
    return rows


def bridge_rows(field,native,expand,expected_targets,expected_terms):
    """Exact expansion, aggregate per target; independently check field residues."""
    acc=defaultdict(list);evidence=[];modular=defaultdict(lambda:[0]*len(field.points))
    evaluators=[field.evaluator(p) for p in field.points]
    for row in native:
        key=tuple(row["indices"]);value=field.decode(row["rational"])
        encoded=[]
        for term in expand(key).terms:
            target=inv.tuple12(term.kira_indices)
            v=field.exact(term.coefficient)
            require(bool(v),"zero bridge factor")
            acc[target].append(value*v)
            encoded.append({"indices":list(target),"rational":field.encode(v)})
            for n,point in enumerate(field.points):
                prime=point[0]
                modular[target][n]=(modular[target][n]+field.residue(value,point)*evaluators[n](term.coefficient))%prime
        require(bool(encoded),"empty bridge expansion")
        evidence.append({"native_indices":list(key),"terms":encoded})
    require(set(acc)==set(expected_targets) and sum(len(x["terms"]) for x in evidence)==expected_terms,
            "bridge target/expansion coverage mismatch")
    canonical=[]
    for k,parts in sorted(acc.items()):
        value=field.pairwise_sum(parts)
        field.check(value,modular[k])
        canonical.append({"indices":list(k),"rational":field.encode(value),"nonzero":bool(value),
                          "modular_residues":modular[k]})
    return canonical,evidence


def native_definition():
    from three_loop.integral_family import q01_denominator_expressions,Q01_SEED
    from three_loop.kira_backend import Q01_KIRA_TO_QED_PHYSICAL
    from three_loop.kira_isp_bridge import q01_native_isp_polynomial
    def latex(e):
        return sp.latex(e,symbol_names={s:r"\cdot ".join(str(s).split("__")[1:])
                                       for s in e.free_symbols if str(s).startswith("SP__")})
    return {"coordinate":"Q01_native_linear_ISP","physical_count":9,"seed":list(Q01_SEED.as_tuple()),
            "denominators":[{"slot":i,"expression":str(x),"latex":latex(x)}
                            for i,x in enumerate(q01_denominator_expressions(),1)],
            "bridge":{"kira_to_native_physical":list(Q01_KIRA_TO_QED_PHYSICAL),
                      "physical_sign":"(-1)^sum(native physical powers)",
                      "native_ISP_in_canonical_coordinates":[str(x) for x in q01_native_isp_polynomial()],
                      "mass_convention":"Historical bridge m2=1; native coefficient m retained; physical normalization unresolved."}}


def common_context(root,g):
    from three_loop.projector import three_loop_magnetic_projector
    families,diagrams,definitions,catalogue,manifest=inv.load_scope(root)
    basis=diagrams[g]
    topo=next(x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"] if x["id"]==g)
    formal=next(x for x in manifest["files"] if x["diagram_id"]==g)
    rec=inv.check_input(root,formal,topo)
    require(rec["status"]=="MATCH","formal graph/input mismatch")
    d,z=sp.symbols("d z")
    projector=three_loop_magnetic_projector(D=d,z=z)
    return basis,definitions["families"][basis["family"]],rec,topo,projector


def q01_or_q41(root,g):
    from examples import three_loop_exact_coefficients as batch
    from examples import three_loop_q41_coefficient_adapter as q41
    from three_loop.kira_isp_bridge import expand_qedcalc_integral_to_kira
    from three_loop.canonical_family_bootstrap import q01_reuse_witness
    from examples import three_loop_q01_projected_amplitude_master_coefficients as q01
    basis,definition,formal,topo,projector=common_context(root,g)
    c=next(c for c in inv.load_scope(root)[3]["families"] if c["family"]==basis["family"])
    keys=tuple(inv.parse_key(x,basis["family"]) for x in c["masters"])
    ref=batch.reference_q01(root,basis,keys,batch.registry(root))
    refs=ref["replay"]["signature"]
    field=core.ExactField(refs["symbols"],refs["points"])
    # Retain exact source bytes, not just the SHA/path used by the downstream archive.
    sources=[formal_source(root,formal)]
    # Formal input verification uses the historical text SHA, not an arbitrary replacement.
    if g=="Q01":
        require(all(refs["formal_input"][k]==formal[k] for k in ("path","status","sha256")),
                "Q01 historical formal input mismatch")
        f=refs["source_files"]["native"]
        require(q01.SOURCE==root/f["path"],"unexpected Q01 native source path")
        sources.append(source(root,f["path"],f["sha256"]))
        for path,sha in refs["code"].items():
            require(inv.sha((root/path).read_bytes())==sha,"registered Q01 source code changed: "+path)
        pairs=[(k,v) for k,v,_ in q01._load_projected_terms()]
        target_record=refs["source_files"]["targets944"]
        sources.append(source(root,target_record["path"],target_record["sha256"]))
        targets=q01._load_family_file(root/target_record["path"],944)
        provenance={"reference_archive_sha256":batch.Q01_ARCHIVE_SHA,"source_kind":"historical saved native projection",
                    "source_code":refs["code"],"physical_mapping_witness":None,
                    "historical_raw_trace_observations":[inv.pinned_record(root,root/"output"/name) for name in
                    ("3loop_q01_projected_scalar.txt","3loop_q01_projected_scalar_pq.txt")]}
    else:
        sources.append(source(root,q41.REPORT,q41.REPORT_SHA))
        sources.append(source(root,q41.NATIVE,q41.NATIVE_SHA))
        prep=q41.receipt(source_bytes(sources[-2]));sig=prep["signature"]
        require(sig["basis"]==basis and sig["formal_input"]==formal,"Q41 preparation scope mismatch")
        q41.verify_sources(root,sig)
        require(sig["symbols"]==refs["symbols"] and sig["points"]==refs["points"]
                and sig["source_files"]==refs["source_files"],"Q41 historical field/source binding mismatch")
        q01_topo=next(x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"] if x["id"]=="Q01")
        require(q01_reuse_witness(topo,q01_topo)==sig["witness"],"Q41 coordinate witness mismatch")
        pairs=q41.decode_native(source_bytes(sources[-1]),q41.NATIVE_SHA,q41.FP,field,910)
        targets={inv.tuple12(k) for k in prep["canonical_targets"]}
        provenance={"reference_archive_sha256":batch.Q01_ARCHIVE_SHA,"source_kind":"Q41 own saved native projection in reflected Q01 coordinates",
                    "preparation_fingerprint":q41.FP,"physical_mapping_witness":sig["witness"],"source_code":sig["code"],
                    "raw_trace_available_not_reverified":False}
    native=rows_from_pairs(field,pairs)
    require(len(native)==910,"unexpected native projection count")
    ndef=native_definition()
    for row in native:
        powers=[a-b for a,b in zip(ndef["seed"],row["indices"])]
        require(all(p>=0 for p in powers),"source not a polynomial numerator in native seed coordinates")
        row["numerator_powers"]=powers
    print("PROJECTED_AMPLITUDE_NATIVE_LOADED",g,len(native),flush=True)
    canonical,bridge=bridge_rows(field,native,expand_qedcalc_integral_to_kira,targets,2566)
    print("PROJECTED_AMPLITUDE_CANONICAL_AGGREGATED",g,len(canonical),flush=True)
    # Actual pre/post-bridge coefficients, never master coefficients.
    return build_archive(g,basis,definition,formal,topo,projector,field,sources,provenance,
                         native=native,native_def=ndef,canonical=canonical,bridge=bridge)


def q08(root,report_path=None):
    from examples import three_loop_q08_coefficient_prepare as prep
    basis,definition,formal,topo,projector=common_context(root,"Q08")
    candidates=sorted((root/"output/three_loop_coefficient_prepare/Q08").glob("*/prepare_report.json"))
    if report_path is None:
        require(len(candidates)==1,"Q08 needs exactly one completed preparation or --prepare-report")
        path=candidates[0]
    else:
        path=Path(report_path)
        path=path if path.is_absolute() else root/path
        require(path.resolve() in [p.resolve() for p in candidates],"Q08 receipt not in expected preparation directories")
    r=inv.read_json(path);sig=r["signature"]
    require(r["status"]=="Q08_CANONICAL_DEMAND_READY_REDUCTION_REVIEW_REQUIRED"
            and r["diagram"]=="Q08" and r["family"]==basis["family"] and r["basis_id"]==basis["basis_id"]
            and r["fingerprint"]==core.digest(sig)==path.parent.name
            and sig["basis"]==basis and sig["formal_input"]==formal,"Q08 preparation scope mismatch")
    current,_,atoms,raw,registered=prep.context(root)
    require(current==sig,"Q08 preparation fingerprint source/runtime changed")
    field=core.ExactField(sig["symbols"],sig["points"])
    cp=path.parent/"canonical_projection.json";sc=path.parent/"scalar_projection.json"
    records=[formal_source(root,formal),source(root,path.relative_to(root)),
             source(root,cp.relative_to(root),r["canonical_projection_sha256"])]
    obj=json.loads(source_bytes(records[-1]))
    require(obj["diagram"]=="Q08" and obj["family"]==basis["family"] and obj["fingerprint"]==r["fingerprint"]
            and obj["rows_sha256"]==core.digest(obj["rows"]),"Q08 canonical checkpoint invalid")
    records.append(source(root,sc.relative_to(root),obj["scalar_sha256"]))
    s=json.loads(source_bytes(records[-1]))
    require(s["diagram"]=="Q08" and s["fingerprint"]==r["fingerprint"] and s["rows_sha256"]==core.digest(s["rows"]),
            "Q08 scalar checkpoint invalid")
    # Re-evaluate the saved scalar polynomial, not the gamma trace.
    rows=[];parts=[];seen=set()
    for row in s["rows"]:
        powers=tuple(row["powers"])
        require(len(powers)==len(atoms)==12 and all(type(x) is int and x>=0 for x in powers)
                and powers not in seen,"Q08 scalar monomial invalid")
        seen.add(powers);v=field.decode(row["rational"])
        require(bool(v),"zero scalar coefficient")
        rows.append({"indices":list(powers),"rational":row["rational"]})
        parts.append(v.as_expr()*sp.prod(a**p for a,p in zip(atoms,powers)))
    require(len(rows)==r["scalar_term_count"],"Q08 scalar count mismatch")
    m2,m=sp.symbols("m2 m")
    print("PROJECTED_AMPLITUDE_SCALAR_LOADED","Q08",len(rows),flush=True)
    calculated,seed,mapping,sign=prep.map_numerator(sp.Add(*parts),atoms,[e.xreplace({m2:m**2}) for e in raw],
                       [e.xreplace({m2:m**2}) for e in registered],7,field)
    require(calculated==obj["rows"] and [x["indices"] for x in calculated]==r["canonical_targets"]
            and len(calculated)==r["canonical_target_count"] and list(seed)==sig["seed"]
            and list(mapping)==sig["raw_to_registered"] and sign==sig["physical_sign"],
            "Q08 scalar-to-canonical exact replay mismatch")
    canonical=[]
    for row in calculated:
        value=field.decode(row["rational"])
        canonical.append({**row,"nonzero":bool(value),"modular_residues":[field.residue(value,p) for p in field.points]})
    provenance={"source_kind":"Q08 own post-on-shell scalar polynomial; exact direct coordinate replay",
                "preparation_fingerprint":r["fingerprint"],"source_code":sig["code"],
                "coordinate_conversion":{"seed":list(seed),"raw_to_registered":list(mapping),"physical_sign":sign,
                                         "registered_expression_m2_replaced_by_m_squared":True}}
    return build_archive("Q08",basis,definition,formal,topo,projector,field,records,provenance,
                         canonical=canonical,scalar=rows,scalar_atoms=[str(a) for a in atoms])


def build_archive(g,basis,definition,formal,topo,projector,field,sources,provenance,*,canonical,
                  native=None,native_def=None,bridge=None,scalar=None,scalar_atoms=None):
    sections={}
    if native is not None:
        sections["native"]={"coordinate":native_def,"rows":native}
    if scalar is not None:
        sections["scalar"]={"coordinate":{"atoms":scalar_atoms},"rows":scalar}
    sections["canonical"]={"coordinate":definition,"rows":canonical}
    obj={"schema_version":1,"status":STATUS,"diagram":g,"basis":basis,"formal_input":formal,
         "topology":topo,"catalogue_sha256":inv.CATALOGUE_SHA,"definitions_sha256":inv.DEFINITIONS_SHA,"symbols":list(field.names),"points":[list(p) for p in field.points],
         "projector":{"convention":"finite q Pauli projector, spin sums and 1/m^2 trace normalization",
                      "a":field.encode(field.exact(projector.a)),"b":field.encode(field.exact(projector.b))},
         "scope":{"quantity":"projected scalar sum prior to IBP; overall common physical prefactor omitted",
                  "overall_physical_prefactor":None,"physical_normalization_reconciled":False,
                  "raw_gamma_trace_recomputed":False,"master_coefficients":False,
                  "gauge_scope":"saved source convention only; no general alpha reconstruction"},
         "sources":sources,"provenance":provenance,"sections":sections,
         "bridge_contributions":bridge,"registry_promoted":False}
    obj["fingerprint"]=core.digest(obj)
    return obj


def validate(obj):
    require(obj["status"]==STATUS and obj["registry_promoted"] is False and obj["scope"]["master_coefficients"] is False,
            "wrong projection archive status")
    require(core.digest({k:v for k,v in obj.items() if k!="fingerprint"})==obj["fingerprint"],"projection archive fingerprint mismatch")
    require(obj["catalogue_sha256"]==inv.CATALOGUE_SHA and obj["definitions_sha256"]==inv.DEFINITIONS_SHA,
            "registered basis definition binding mismatch")
    field=core.ExactField(obj["symbols"],obj["points"])
    for record in obj["sources"]:
        source_bytes(record)
    for name,sec in obj["sections"].items():
        keys=[inv.tuple12(r["indices"]) for r in sec["rows"]]
        require(bool(keys) and len(keys)==len(set(keys)),"projection row keys invalid")
        for row in sec["rows"]:
            v=field.decode(row["rational"])
            if name=="canonical":
                field.check(v,row["modular_residues"])
                require(bool(v)==row["nonzero"],"canonical zero marker mismatch")
            else:
                require(bool(v),"zero source term")
            if name=="native":
                require(row["numerator_powers"]==[a-b for a,b in zip(sec["coordinate"]["seed"],row["indices"])]
                        and all(p>=0 for p in row["numerator_powers"]),"numerator reconstruction mismatch")
    if "native" in obj["sections"]:
        native={tuple(r["indices"]):field.decode(r["rational"]) for r in obj["sections"]["native"]["rows"]}
        accum=defaultdict(list);seen=set()
        for b in obj["bridge_contributions"]:
            key=tuple(b["native_indices"])
            require(key in native and key not in seen,"bridge native index mismatch")
            seen.add(key)
            for r in b["terms"]:
                accum[tuple(r["indices"])].append(native[key]*field.decode(r["rational"]))
        target={tuple(r["indices"]):field.decode(r["rational"]) for r in obj["sections"]["canonical"]["rows"]}
        require(seen==set(native) and set(accum)==set(target)
                and all(field.pairwise_sum(v)==target[k] for k,v in accum.items()),"exact bridge reconstruction mismatch")
    return field


def render_term(row,i,kind,g,symbols):
    args=",".join(formula.tex_name(s) for s in symbols);label={"native":"A^N","canonical":"A","scalar":"B"}[kind]
    key=",".join(map(str,row["indices"]))
    lines=[f"## Term {i}","", "$$",rf"\boldsymbol{{a}}_{{{i}}}=({key})","$$","",
           "$$",rf"{label}_{{{g},{i}}}({args})=\frac{{N_{{{i}}}({args})}}{{D_{{{i}}}({args})}}","$$",""]
    if kind=="native":
        lines+=["$$",rf"\boldsymbol{{b}}_{{{i}}}=({','.join(map(str,row['numerator_powers']))})","$$",""]
    for side,letter,poly in (("numerator","n","N"),("denominator","h","D")):
        groups=formula.grouped(row["rational"][side],len(symbols))
        lines += [f"### {side.title()}",""]
        if not groups:
            lines += ["$$",rf"{poly}_{{{i}}}=0","$$",""]
            continue
        names=[formula.tex_name(s) for s in symbols]
        prod="".join(rf"{name}^{{b_{{{j}}}}}" for j,name in enumerate(names[1:],1))
        lines += ["$$",rf"{poly}_{{{i}}}({args})=\sum_{{\boldsymbol b\in S}}{letter}_{{\boldsymbol b}}({names[0]}){prod}","$$",
                  "", "Unlisted exponent groups and powers are zero. Groups follow the remaining symbols in order.",""]
        start=len(lines)
        for k,values in groups.items():
            lines+=formula.group_formula(letter,k,values,symbols[0])
        require(formula.parse_group_formula(lines[start:],letter,symbols[0],len(symbols))==groups,"projection formula roundtrip mismatch")
    return lines


def materialize(obj,output,volume_size=100):
    field=validate(obj);g=obj["diagram"]
    require(g in inv.EXPECTED_IDS and volume_size>0,"invalid diagram or volume size")
    files={f"{g}.json":formula.compact(obj)}
    lines=[f"# {g} — exact projected amplitude (pre-IBP)","",
           "Candidate; this is the projected scalar source sum, not master coefficients. Physical prefactor and normalization unresolved.","",
           f"Basis: `{obj['basis']['basis_id']}`; formal input: `{obj['formal_input']['path']}`.","",
           "Finite-q Pauli projector (spin sums, gamma and pair branches):","",
           "$$",r"\frac1{m^2}(\not p'+m)\left[a\gamma_\mu+b\frac{(p'+p)_\mu}{m}\right](\not p+m)","$$","",
           "$$",r"a="+sp.latex(field.decode(obj["projector"]["a"]).as_expr())+"\n"+r"\qquad b="+sp.latex(field.decode(obj["projector"]["b"]).as_expr()),"$$","",
           "$$",r"p^2=p'^2=m^2,\qquad q=p'-p,\qquad z=q^2/m^2","$$","",
           f"Source scope: {obj['provenance']['source_kind']}. Raw gamma trace not recomputed.","",
           f"[Machine-readable source and exact coefficients]({g}.json)",""]
    if "native" in obj["sections"]:
        n=obj["sections"]["native"]["coordinate"]
        lines+=["## Native integral and reconstructed numerator","",
                "$$",rf"\widetilde{{\mathcal A}}_{{{g}}}=\sum_i A^N_{{{g},i}}J(\boldsymbol a_i)","$$","",
                "$$",r"J(\boldsymbol a)=\int\frac{d^dk\,d^dl\,d^dr}{\prod_{v=1}^{12}D_v^{a_v}}","$$","",
                "$$",rf"\mathcal N_{{{g}}}(D)=\sum_i A^N_{{{g},i}}\prod_{{v=1}}^{{12}}D_v^{{b_{{i,v}}}},\quad \boldsymbol b_i=\boldsymbol s-\boldsymbol a_i","$$","",
                "Reconstructed numerator in native denominator coordinates (not an independently preserved unreduced gamma trace).","",
                f"Seed: `{n['seed']}`.","",
                "| Slot | Exact expression |","|---:|---|"]
        for entry in n["denominators"]:
            lines.append(f"| {entry['slot']} | ${entry['latex']}$ |")
        lines += ["",f"Physical permutation (Kira to native): `{n['bridge']['kira_to_native_physical']}`.",
                  f"ISP expressions: `{n['bridge']['native_ISP_in_canonical_coordinates']}`.",
                  n["bridge"]["mass_convention"],"",
                  "Exact individual bridge factors are retained in the JSON, including cancellations.", ""]
        witness=obj["provenance"].get("physical_mapping_witness")
        if witness is not None:
            lines += ["Diagram-to-native coordinate witness: `"+json.dumps(witness,ensure_ascii=False)+"`.",""]
    if "scalar" in obj["sections"]:
        lines+=["## Saved scalar polynomial","",
                "$$",rf"\mathcal N_{{{g}}}=\sum_i B_{{{g},i}}\prod_{{v=1}}^{{12}}S_v^{{a_{{i,v}}}}","$$","",
                "Ordered scalar products: "+", ".join(f"`{x}`" for x in obj["sections"]["scalar"]["coordinate"]["atoms"])+".","",
                "Direct coordinate conversion: `"+json.dumps(obj["provenance"]["coordinate_conversion"])+"`.",""]
    lines+=["## Registered-coordinate scalar sum before IBP","",
            "$$",rf"\widetilde{{\mathcal A}}_{{{g}}}=\sum_i A_{{{g},i}} I_F(\boldsymbol a_i)","$$","",
            "Canonical zero coefficients, if present, remain in the demand list. Registered inverse propagators:",
            "", "$$",r"I_F(\boldsymbol a)=\int\frac{d^dk\,d^dl\,d^dr}{\prod_{v=1}^{12}P_v^{a_v}}",
            "$$","","Here the listed inverse propagator is interpreted as momentum squared minus mass squared in the registered convention. Physical overall integration normalization remains unresolved.","","",
            "| Slot | Momentum | Mass squared |","|---:|---|---|"]
    for i,p in enumerate(obj["sections"]["canonical"]["coordinate"]["propagators"],1):
        lines.append(f"| {i} | `{p['momentum']}` | `{p['mass']}` |")
    counts={};matches=0
    for kind,sec in obj["sections"].items():
        rows=sec["rows"];counts[kind]=len(rows)
        lines+=["",f"## {kind.title()} coefficient volumes ({len(rows)} terms)",""]
        for start in range(0,len(rows),volume_size):
            end=min(start+volume_size,len(rows));name=f"{g}_{kind}_{start+1:04}_{end:04}.md"
            content=[f"# {g} — {kind} terms {start+1}–{end}","",f"[Definitions and scope]({g}.md)",""]
            for i,row in enumerate(rows[start:end],start+1):
                content+=render_term(row,i,kind,g,obj["symbols"]);matches+=1
            files[name]=("\n".join(content)+"\n").encode("utf-8")
            lines.append(f"- [{name}]({name})")
    lines+=["","## Exact source receipts",""]
    for record in obj["sources"]:
        lines.append(f"- `{record['path']}`: SHA256 `{record['sha256']}` (original bytes embedded in JSON)")
    files[f"{g}.md"]=("\n".join(lines)+"\n").encode("utf-8")
    manifest={"status":STATUS,"diagram":g,"fingerprint":obj["fingerprint"],"counts":counts,
              "formula_roundtrip_matches":matches,"canonical_nonzero_count":sum(r["nonzero"] for r in obj["sections"]["canonical"]["rows"]),
              "registry_promoted":False,
              "files":[{"path":name,"sha256":inv.sha(data)} for name,data in sorted(files.items())]}
    files["manifest.json"]=formula.compact(manifest)
    dest=Path(output)/g/obj["fingerprint"]
    if dest.exists():
        require(set(p.name for p in dest.iterdir())==set(files)
                and all((dest/n).read_bytes()==v for n,v in files.items()),"existing projection candidate conflict")
    else:
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".projection-") as tmp:
            stage=Path(tmp)/"archive";stage.mkdir()
            for n,v in files.items():
                (stage/n).write_bytes(v)
                require((stage/n).read_bytes()==v,"projection candidate write mismatch")
            stage.rename(dest)
    return dest,manifest


def main(args,root=ROOT):
    index=inv.read_json(root/REGISTRY)
    require(index["catalogue_sha256"]==inv.CATALOGUE_SHA and index["definitions_sha256"]==inv.DEFINITIONS_SHA
            and index["diagram_count"]==len(inv.EXPECTED_IDS)
            and index["registered_diagrams"]==len(index["entries"])
            and len({e["diagram"] for e in index["entries"]})==len(index["entries"]),
            "projected amplitude archive index scope mismatch")
    diagrams=[args.diagram] if args.diagram else ["Q01","Q41"]
    require(args.prepare_report is None or diagrams==["Q08"],"--prepare-report is Q08 only")
    for g in diagrams:
        print("PROJECTED_AMPLITUDE_ARCHIVE_START",g,flush=True)
        if g=="Q08":
            obj=q08(root,args.prepare_report)
        else:
            obj=q01_or_q41(root,g)
        obj["provenance"]["archive_generator_sha256"]=inv.sha(Path(__file__).read_bytes())
        obj["fingerprint"]=core.digest({k:v for k,v in obj.items() if k!="fingerprint"})
        for record in obj["sources"]:
            require(inv.sha(inv.read_bytes(root/record["path"]))==record["sha256"],
                    "source changed before archive write")
        dest,m=materialize(obj,root/OUTPUT)
        print("PROJECTED_AMPLITUDE_ARCHIVE_CANDIDATE",json.dumps({"diagram":g,"counts":m["counts"],
              "formula_roundtrip_matches":m["formula_roundtrip_matches"],"canonical_nonzero_count":m["canonical_nonzero_count"],"archive":str(dest/f"{g}.json"),
              "archive_sha256":inv.sha((dest/f"{g}.json").read_bytes()),"manifest":str(dest/"manifest.json"),
              "manifest_sha256":inv.sha((dest/"manifest.json").read_bytes())}),flush=True)
    return 0


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--diagram",choices=SUPPORTED)
    p.add_argument("--prepare-report",type=Path)
    p.add_argument("--guard",action="store_true")
    p.add_argument("--hours",choices=(2,12,24),type=int,default=None)
    args=p.parse_args()
    if args.guard:
        from examples.three_loop_stage5_vp05_native_resource_guard import supervise
        sys.exit(supervise([sys.executable,"-u","-m","examples.three_loop_projected_amplitude_archive",
                            *[a for a in sys.argv[1:] if a!="--guard"]],
                           None if args.hours is None else args.hours*3600,ROOT))
    sys.exit(main(args))
