"""Lossless, diagram-independent candidate archive generation.

An audited common-API report is required. Validation is receipt/representation
validation, not a new evaluation of source IBP identities. Never changes the
official registry; promotion remains an explicit reviewed repository operation.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import tempfile

from three_loop import exact_master_coefficient_api as core

require=core.require


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(obj):
    return (json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf-8")


def verify_report(raw, expected_sha, basis, ordered_keys, reference=None):
    require(sha(raw)==expected_sha,"coefficient report hash mismatch")
    obj=json.loads(raw)
    require(compact(obj)==raw,"noncanonical common report serialization")
    sig=obj["signature"]
    require(core.digest(sig)==obj["fingerprint"] and obj["diagram"]==sig["diagram"]
            and obj["family"]==sig["family"]==basis["family"]
            and obj["basis_id"]==sig["basis_id"]==basis["basis_id"]
            and obj["diagram"] in basis["diagram_ids"] and sig["bindings"]["basis"]==basis,
            "coefficient report scope mismatch")
    require(sig["masters"]==[list(k) for k in ordered_keys]
            and len(ordered_keys)==len(set(ordered_keys))==basis["master_count"]
            and obj["coefficient_count"]==obj["exact_matches"]==len(ordered_keys)
            and len(obj["coefficients"])==len(obj["independent_audits"])==len(ordered_keys)
            and obj["registry_promoted"] is False and obj["overall_physical_prefactor"] is None
            and obj["shared_source_parsers_and_bridge"] is True
            and obj["independent_ibp_identity_proof"] is False,"certificate count or scope mismatch")
    if obj["status"]=="COMMON_EXACT_COEFFICIENT_REGRESSION_PASS":
        require(reference is not None and len(reference)==len(ordered_keys)
                and core.digest(reference)==sig["reference_sha256"]
                and obj["reference_matches"]==len(ordered_keys),"missing registered reference binding")
    else:
        require(obj["status"]=="COMMON_EXACT_COEFFICIENT_AUDITED_PENDING_ARCHIVE"
                and reference is None and sig["reference_sha256"] is None
                and obj["reference_matches"] is None,"unsupported candidate status")
    field=core.ExactField(sig["symbols"],sig["points"])
    nonzero=0
    for i,(row,audit,key) in enumerate(zip(obj["coefficients"],obj["independent_audits"],ordered_keys),1):
        require(row["master_number"]==audit["master_number"]==i
                and tuple(row["indices"])==tuple(audit["indices"])==key
                and audit["fingerprint"]==obj["fingerprint"]
                and audit["claim_sha256"]==core.digest(row["rational"]) and audit["exact_equal"] is True,
                "independent audit claim binding mismatch")
        require(all(re.fullmatch(r"[0-9a-f]{64}",audit[name]) for name in
                  ("source_numerator_sha256","common_denominator_sha256","cross_product_sha256")),
                "invalid exact polynomial digest")
        v=field.decode(row["rational"])
        field.check(v,row["modular_residues"])
        require(bool(v)==row["nonzero"],"coefficient zero marker mismatch")
        nonzero+=bool(v)
        if reference is not None:
            old=reference[i-1]
            require(old["master_number"]==i and tuple(old["indices"])==key
                    and v==field.decode(old["rational"]),"registered exact reference mismatch")
    require(nonzero==obj["nonzero_count"],"nonzero count mismatch")
    return obj


def grouped(terms,width):
    out=defaultdict(list);seen=set()
    for powers,scalar in terms:
        key=tuple(powers)
        require(len(key)==width and all(type(k) is int and k>=0 for k in key)
                and key not in seen,"invalid sparse monomial")
        f=Fraction(scalar)
        require(f and str(f)==scalar,"invalid scalar")
        seen.add(key)
        out[key[1:]].append((key[0],scalar))
    return {k:sorted(v,reverse=True) for k,v in sorted(out.items())}


def tex_name(name):
    require(bool(re.fullmatch(r"[A-Za-z_]\w*",name,re.ASCII)),"invalid symbol")
    return name if len(name)==1 else r"\mathrm{"+name.replace("_",r"\_")+"}"


def group_formula(label,key,terms,primary):
    var=tex_name(primary)
    tokens=[]
    for power,scalar in terms:
        f=Fraction(scalar);v=abs(f)
        mag=str(v.numerator) if v.denominator==1 else rf"\frac{{{v.numerator}}}{{{v.denominator}}}"
        tokens.append(("-" if f<0 else "+")+mag+(rf"\,{var}^{{{power}}}" if power else ""))
    if tokens[0].startswith("+"):
        tokens[0]=tokens[0][1:]
    encoded=",".join(map(str,key)) if key else "empty"
    lines=[]
    for start in range(0,len(tokens),2):
        prefix=rf"{label}_{{{encoded}}}({var})&=" if start==0 else r"&\quad "
        lines.append(prefix+" ".join(tokens[start:start+2]))
    return ["$$",r"\begin{aligned}",(r" \\"+"\n").join(lines),r"\end{aligned}","$$",""]


def parse_group_formula(lines,label,primary,width):
    var=re.escape(tex_name(primary))
    text="\n".join(lines)
    pat=rf"\\begin\{{aligned\}}\n{label}_\{{([0-9,]+|empty)\}}\({var}\)&=(.*?)\n\\end\{{aligned\}}"
    token=re.compile(r"([+-]?)(?:\\frac\{(\d+)\}\{(\d+)\}|(\d+))"+rf"(?:\\,{var}\^\{{(\d+)\}})?")
    out={}
    for key,body in re.findall(pat,text,re.S):
        k=tuple(map(int,key.split(","))) if key!="empty" else ()
        require(len(k)==width-1 and k not in out,"invalid displayed group")
        body=body.replace(r" \\"+"\n"+r"&\quad ","").replace(" ","").replace("\n","")
        pos=0;terms=[]
        while pos<len(body):
            match=token.match(body,pos)
            require(match is not None,"unparsed displayed coefficient")
            sign,n,den,integer,power=match.groups()
            require(pos==0 or sign in ("+","-"),"missing displayed sign")
            f=Fraction(int(n or integer),int(den or "1"))
            terms.append((int(power or 0),str(-f if sign=="-" else f)))
            pos=match.end()
        require(bool(terms),"empty displayed group")
        out[k]=terms
    return out


def render_master(row,diagram,family,symbols):
    require(re.fullmatch(r"[A-Za-z0-9_]+",diagram) and re.fullmatch(r"[A-Za-z0-9_]+",family),"bad diagram ID")
    i=row["master_number"]
    key=",".join(map(str,row["indices"]))
    g=diagram.replace("_",r"\_");f=family.replace("_",r"\_")
    names=[tex_name(s) for s in symbols]
    args=",".join(names)
    lines=[f"## Master {i}","", "$$",rf"M_{{{g},{i}}}=I_{{{f}}}({key})","$$","",
           "$$",rf"C_{{{g},{i}}}({args})=\frac{{N_{{{i}}}({args})}}{{D_{{{i}}}({args})}}","$$",""]
    for side,label,poly in (("numerator","n","N"),("denominator","h","D")):
        groups=grouped(row["rational"][side],len(names))
        lines += [f"### {side.title()}",""]
        if not groups:
            lines += ["$$",rf"{poly}_{{{i}}}=0","$$",""]
            continue
        primary=names[0]
        prod="".join(rf"{name}^{{b_{{{j}}}}}" for j,name in enumerate(names[1:],1))
        lines += ["$$",rf"{poly}_{{{i}}}({args})=\sum_{{\boldsymbol b\in S_{{{poly}}}}}"
                  rf"{label}_{{\boldsymbol b}}({primary}){prod}","$$","",
                  "The ordered group exponents correspond to the remaining coefficient symbols. "
                  "All unlisted groups and powers are zero. For a univariate field, empty denotes the only group.",""]
        start=len(lines)
        for group,terms in groups.items():
            lines+=group_formula(label,group,terms,symbols[0])
        require(parse_group_formula(lines[start:],label,symbols[0],len(names))==groups,
                "formula roundtrip mismatch")
    return lines


def materialize(raw,expected_sha,basis,ordered_keys,definition,output,*,reference=None,volume_size=10):
    """Write candidate JSON/Markdown/manifest in a new immutable directory."""
    report=verify_report(raw,expected_sha,basis,ordered_keys,reference)
    require(volume_size>0 and definition["basis_id"]==basis["basis_id"],"invalid archive definition")
    g=report["diagram"]
    status="AUDITED_EXACT_COEFFICIENT_ARCHIVE_CANDIDATE"
    candidate={"schema_version":1,"status":status,"diagram_id":g,"family_id":basis["family"],
               "basis":basis,"definition":definition,"coefficient_symbols":report["signature"]["symbols"],
               "coefficient_count":len(ordered_keys),"nonzero_count":report["nonzero_count"],
               "scope":{"quantity":"saved projected scalar sum in registered coordinates",
                        "overall_physical_prefactor":None,"physical_normalization_reconciled":False,
                        "independent_ibp_identity_proof":False,"renormalized_F2":False},
               "common_report_sha256":expected_sha,"common_report":report,"registry_promoted":False}
    files={f"{g}.json":compact(candidate)}
    symbols=report["signature"]["symbols"]
    parts=[]
    for start in range(0,len(ordered_keys),volume_size):
        end=min(start+volume_size,len(ordered_keys))
        name=f"{g}_{start+1:04}_{end:04}.md";parts.append(name)
        lines=[f"# {g} — masters {start+1}–{end}","",f"[Archive scope and integral definitions]({g}.md)",""]
        for row in report["coefficients"][start:end]:
            lines+=render_master(row,g,basis["family"],symbols)
        files[name]=("\n".join(lines)+"\n").encode("utf-8")
    lines=[f"# {g} — exact master coefficient candidate","",
           "Saved projected scalar coefficients; independent exact source-sum audit passed. "
           "Not an official registration, independent IBP derivation, or physical normalization proof.","",
           f"Basis: `{basis['basis_id']}`; definition SHA256: `{basis['definition_sha256']}`.","",
           "Coefficient symbols: "+", ".join(f"`{s}`" for s in symbols)+".","",
           "$$",rf"\widetilde{{\mathcal A}}_{{{g}}}=\sum_{{j=1}}^{{{len(ordered_keys)}}}C_{{{g},j}}M_{{{g},j}}","$$","",
           "Registered inverse propagators (ordered, Q^2 minus mass squared):","",
           "| Slot | Momentum | Mass squared |","|---:|---|---|"]
    for i,p in enumerate(definition["propagators"],1):
        lines.append(f"| {i} | `{p['momentum']}` | `{p['mass']}` |")
    lines += ["","## Formula volumes","",*[f"- [{name}]({name})" for name in parts],"",
              f"[Machine-readable candidate]({g}.json)","",
              f"Source common coefficient report SHA256: `{expected_sha}`.",""]
    files[f"{g}.md"]=("\n".join(lines)+"\n").encode("utf-8")
    manifest={"schema_version":1,"status":status,"diagram":g,"family":basis["family"],"basis_id":basis["basis_id"],
              "report_sha256":expected_sha,"coefficient_count":len(ordered_keys),
              "exact_matches":report["exact_matches"],"reference_matches":report["reference_matches"],
              "polynomial_terms":sum(len(side) for row in report["coefficients"] for side in row["rational"].values()),
              "formula_roundtrip_matches":len(ordered_keys),"registry_promoted":False,
              "files":[{"path":name,"sha256":sha(data)} for name,data in sorted(files.items())]}
    files["manifest.json"]=compact(manifest)
    require(compact(json.loads(files[f"{g}.json"])["common_report"])==raw,"embedded report not reversible")
    dest=Path(output)/g/report["fingerprint"]
    if dest.exists():
        require(set(p.name for p in dest.iterdir())==set(files)
                and all((dest/name).read_bytes()==data for name,data in files.items()),
                "candidate already exists with different files; refuse overwrite")
        return dest,manifest
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix=".candidate-") as tmp:
        stage=Path(tmp)/"archive";stage.mkdir()
        for name,data in files.items():
            (stage/name).write_bytes(data)
        for name,data in files.items():
            require((stage/name).read_bytes()==data,"candidate disk write mismatch")
        stage.rename(dest)
    return dest,manifest
