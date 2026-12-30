"""Generate Q01's registered projected-scalar coefficient archive from pinned receipts.

No solver or historical artifact mutation. Exact receipt bytes are preserved
through nested JSON objects and canonical compact serialization. Formula
documents are lossless grouped polynomial expansions in m,z and d.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import re

from examples import three_loop_coefficient_inventory as inv
from examples import three_loop_q01_exact_replay as replay
from examples import three_loop_q01_independent_coefficient_audit as audit

AUDIT_SHA = "fb276da7fbb4aca3b716851aa84db25c3afc2797905f70ea01480011da0c3915"
REPLAY_LOG_SHA = "5e90847ae29c95d9498230b90ffbd6c9a8094542abc204d2d495e39736bdc2de"
AUDIT_LOG_SHA = "d0c2acb67847019898361f2ab46c209919c3daac2506dc0263f5d33100ff4d4b"
DATA = Path("data/three_loop_master_coefficients")
DOC = Path("doc/three_loop_master_coefficients")
require = inv.require


def compact(obj):
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":"))+"\n").encode("utf-8")


def verified_receipts(replay_bytes, audit_bytes, replay_log, audit_log, keys, basis):
    for raw, expected in ((replay_bytes,audit.REPORT_SHA),(audit_bytes,AUDIT_SHA),
                          (replay_log,REPLAY_LOG_SHA),(audit_log,AUDIT_LOG_SHA)):
        require(inv.sha(raw)==expected,"pinned receipt/log hash mismatch")
    r, a = json.loads(replay_bytes), json.loads(audit_bytes)
    require(compact(r)==replay_bytes and compact(a)==audit_bytes,"receipt serialization mismatch")
    values = audit.verify_report(r, keys, basis, r["signature"]["source_files"])
    s = a["signature"]
    code = Path(audit.__file__).read_bytes().replace(b"\r\n",b"\n")
    audit_code_hashes = {inv.sha(code),inv.sha(code.replace(b"\n",b"\r\n"))}
    require(a["status"]=="Q01_INDEPENDENT_EXACT_COEFFICIENT_AUDIT_PASS"
            and a["exact_matches"]==60 and len(a["rows"])==60
            and a["shared_source_parsers_and_bridge"] is True
            and a["independent_ibp_identity_proof"] is False
            and a["overall_physical_prefactor"] is None and not a["registry_promoted"]
            and replay.digest(s)==a["fingerprint"]
            and s["replay_sha256"]==audit.REPORT_SHA
            and s["replay_fingerprint"]==r["fingerprint"]
            and s["basis"]==basis and s["source_files"]==r["signature"]["source_files"]
            and s["audit_code"] in audit_code_hashes,
            "independent audit provenance mismatch")
    for i,(claim,proof,k) in enumerate(zip(r["coefficients"],a["rows"],keys),1):
        require(claim["master_number"]==proof["master_number"]==i
                and inv.tuple12(proof["indices"])==k
                and proof["fingerprint"]==a["fingerprint"]
                and replay.digest(claim["rational"])==proof["claim_sha256"]
                and proof["exact_equal"] is True,"exact audit row binding mismatch")
        require(all(re.fullmatch(r"[0-9a-f]{64}",proof[name]) for name in
                    ("source_numerator_sha256","common_denominator_sha256","cross_product_sha256")),
                "invalid exact polynomial digest")
    logs = [json.loads(l.split(" ",1)[1]) for l in audit_log.decode("utf-16").splitlines()
            if l.startswith("Q01_INDEPENDENT_AUDIT_MASTER ")]
    require([x["done"] for x in logs]==list(range(1,61)), "audit log order mismatch")
    for log,row in zip(logs,a["rows"]):
        require(all(log[k]==row[k] for k in ("raw_terms","denominator_groups",
                   "common_denominator_terms","source_numerator_terms","exact_equal")),
                "audit log row differs")
    for raw, status, digest in ((replay_log,r["status"],audit.REPORT_SHA),
                                (audit_log,a["status"],AUDIT_SHA)):
        terminal = [json.loads(l.split(" ",1)[1]) for l in raw.decode("utf-16").splitlines()
                    if l.startswith(status+" ")]
        require(len(terminal)==1 and terminal[0]["sha256"]==digest,"terminal receipt hash mismatch")
    return r,a,values


def grouped(terms):
    result=defaultdict(list)
    seen=set()
    for exponents, scalar in terms:
        require(len(exponents)==3 and all(type(n) is int and n>=0 for n in exponents),
                "invalid polynomial coordinate")
        k=tuple(exponents)
        f=Fraction(scalar)
        require(k not in seen and f and str(f)==scalar,"invalid polynomial scalar/duplicate")
        seen.add(k)
        power,b,c=k
        result[(b,c)].append((power,scalar))
    return {key:sorted(val,reverse=True) for key,val in sorted(result.items())}


def signed_tex(power, scalar):
    f=Fraction(scalar)
    v=abs(f)
    mag=str(v.numerator) if v.denominator==1 else rf"\frac{{{v.numerator}}}{{{v.denominator}}}"
    return ("-" if f<0 else "+")+mag+(rf"\,d^{{{power}}}" if power else "")


def group_formula(label,b,c,terms):
    tokens=[signed_tex(n,v) for n,v in terms]
    # Every displayed signed term stays explicit, including unit coefficients.
    if tokens[0].startswith("+"):
        tokens[0]=tokens[0][1:]
    lines=[]
    for start in range(0,len(tokens),2):
        text=" ".join(tokens[start:start+2])
        prefix=rf"{label}_{{{b},{c}}}(d)&=" if start==0 else r"&\quad "
        lines.append(prefix+text)
    return ["$$",r"\begin{aligned}",(r" \\"+"\n").join(lines),r"\end{aligned}","$$",""]


def parse_group_formula(lines,label):
    """Parse generated math blocks independently to verify every term."""
    text="\n".join(lines)
    pattern=rf"\\begin\{{aligned\}}\n{label}_\{{(\d+),(\d+)\}}\(d\)&=(.*?)\n\\end\{{aligned\}}"
    groups_found={}
    token=re.compile(r"([+-]?)(?:\\frac\{(\d+)\}\{(\d+)\}|(\d+))(?:\\,d\^\{(\d+)\})?")
    for b,c,body in re.findall(pattern,text,re.S):
        key=(int(b),int(c))
        require(key not in groups_found,"duplicate displayed group")
        body=body.replace(r" \\"+"\n"+r"&\quad ","").replace(" ","").replace("\n","")
        pos=0
        terms=[]
        while pos<len(body):
            match=token.match(body,pos)
            require(match is not None,"unparsed displayed polynomial")
            sign,n,den,integer,power=match.groups()
            require(pos==0 or sign in ("+","-"),"missing displayed term sign")
            f=Fraction(int(n or integer),int(den or "1"))
            if sign=="-":
                f=-f
            terms.append((int(power or "0"),str(f)))
            pos=match.end()
        require(terms,"empty displayed polynomial")
        groups_found[key]=terms
    return groups_found


def render_master(row):
    i=row["master_number"]
    key=",".join(map(str,row["indices"]))
    lines=[f"## Master {i}","", "$$",rf"M_{{Q01,{i}}}=I_{{Q01\_full}}({key})","$$","",
           "$$",rf"C_{{Q01,{i}}}(d,m,z)=\frac{{N_{{{i}}}(d,m,z)}}{{D_{{{i}}}(d,m,z)}}","$$",""]
    for side,label,poly in (("numerator","n","N"),("denominator","h","D")):
        groups=grouped(row["rational"][side])
        if not groups:
            lines += [f"### {side.title()}","", "$$",rf"{poly}_{{{i}}}=0","$$",""]
            continue
        lines += [f"### {side.title()}","",
                  "$$",rf"{poly}_{{{i}}}(d,m,z)=\sum_{{(b,c)\in S_{{{poly}}}}}"
                  rf"{label}_{{b,c}}(d)m^bz^c","$$","",
                  "The set of pairs consists of exactly the groups listed below; all other groups are zero.",""]
        start=len(lines)
        for (b,c),terms in groups.items():
            lines += group_formula(label,b,c,terms)
        require(parse_group_formula(lines[start:],label)==groups,"formula roundtrip mismatch")
    return lines


def index_document(obj,parts):
    basis=obj["basis"]
    lines=["# Q01 — exact master coefficients","",
           "**Registered scope:** saved projected scalar amplitude in the registered Kira coordinates. "
           "All 60 coefficients passed independent exact denominator-cleared identity audit. "
           "No claim of full physical normalization, independent IBP identity proof or renormalized F2(0).","",
           f"Basis: `{basis['basis_id']}` · definition SHA256: `{basis['definition_sha256']}`.","",
           "$$",r"\widetilde{\mathcal A}_{Q01}(d,m,z)=\sum_{j=1}^{60} C_{Q01,j}(d,m,z)M_{Q01,j}","$$","",
           "$$",r"M_{Q01,j}=I_{Q01\_full}(a_{j,1},\ldots,a_{j,12})","$$","",
           "$$",r"I_{Q01\_full}(a)=\int\frac{d^dk\,d^dl\,d^dr}{(i\pi^{d/2})^3}\prod_{i=1}^{12}P_i^{-a_i},\quad P_i=Q_i^2-m_i^2","$$","",
           "Integral measure follows the registered master-basis documentation convention. "
           "The native symbolic mass `m` is retained in coefficients; Kira uses `m2=1` for its coordinates. "
           "Their physical normalization relation and the overall prefactor remain to be reconciled.","",
           "| Slot | Momentum | Mass squared |","|---:|---|---|"]
    for i,p in enumerate(obj["definition"]["propagators"],1):
        lines.append(f"| {i} | `{p['momentum']}` | `{p['mass']}` |")
    lines += ["","## Formula volumes","",
              "Each volume contains exact numerator and denominator polynomials grouped by the powers of "
              "m and z, with explicit univariate polynomials in d. All omitted groups and powers are zero.","",
              *[f"- [{name}]({name})" for name in parts],"",
              "[Machine-readable exact coefficient data](../../data/three_loop_master_coefficients/Q01.json)","",
              "## Verification evidence","",
              "| Evidence | SHA256 |","|---|---|"]
    for name,sha in obj["receipt_sha256"].items():
        lines.append(f"| {name} | `{sha}` |")
    return "\n".join(lines)+"\n"


def generate(output, replay_bytes, audit_bytes, replay_log, audit_log):
    families,_,definitions,catalogue,_=inv.load_scope(inv.ROOT)
    family="Q01_full"
    basis=families[family]
    c=next(c for c in catalogue["families"] if c["family"]==family)
    keys=[inv.parse_key(x,family) for x in c["masters"]]
    r,a,values=verified_receipts(replay_bytes,audit_bytes,replay_log,audit_log,keys,basis)
    obj={"schema_version":1,"status":"REGISTERED_EXACT_PROJECTED_SCALAR_COEFFICIENTS",
         "diagram_id":"Q01","family_id":family,"basis":basis,
         "catalogue_sha256":inv.CATALOGUE_SHA,"definitions_sha256":inv.DEFINITIONS_SHA,
         "definition":definitions["families"][family],"coefficient_symbols":list(replay.NAMES),
         "coefficient_count":60,"nonzero_count":sum(map(bool,values)),
         "scope":{"overall_physical_prefactor":None,"physical_normalization_reconciled":False,
                  "independent_ibp_identity_proof":False,"renormalized_F2":False,
                  "quantity":"saved projected scalar sum in registered Kira coordinates"},
         "receipt_sha256":{"fresh_replay":audit.REPORT_SHA,"independent_exact_audit":AUDIT_SHA,
                           "fresh_replay_log":REPLAY_LOG_SHA,"independent_audit_log":AUDIT_LOG_SHA},
         "replay":r,"independent_exact_audit":a}
    output=Path(output)
    (output/DATA).mkdir(parents=True,exist_ok=True)
    (output/DOC).mkdir(parents=True,exist_ok=True)
    path=output/DATA/"Q01.json"
    require(not path.exists(),"refuse existing archive output")
    path.write_bytes(compact(obj))
    parts=[]
    for start in range(0,60,10):
        name=f"Q01_{start+1:02}_{start+10:02}.md"
        part=output/DOC/name
        require(not part.exists(),"refuse existing formula volume")
        lines=[f"# Q01 — masters {start+1}–{start+10}","",
               "[Archive scope and integral definitions](Q01.md)",""]
        for row in r["coefficients"][start:start+10]:
            lines += render_master(row)
        part.write_bytes(("\n".join(lines)+"\n").encode())
        parts.append(name)
    index=output/DOC/"Q01.md"
    require(not index.exists(),"refuse existing formula index")
    index.write_bytes(index_document(obj,parts).encode())
    files=[DATA/"Q01.json",DOC/"Q01.md",*(DOC/name for name in parts)]
    registry={"schema_version":1,"catalogue_sha256":inv.CATALOGUE_SHA,"definitions_sha256":inv.DEFINITIONS_SHA,
              "diagram_count":72,"coefficient_slots":5999,"registered_diagrams":1,"registered_slots":60,
              "entries":[{"diagram":"Q01","family":family,"basis_id":basis["basis_id"],
                          "status":obj["status"],"coefficient_slots":60,"nonzero":60,
                          "physical_normalization_reconciled":False,"independent_exact_audit_sha256":AUDIT_SHA,
                          "files":[{"path":f.as_posix(),"sha256":inv.sha((output/f).read_bytes())} for f in files]}]}
    registry_path=output/DATA/"index.json"
    require(not registry_path.exists(),"refuse existing registry")
    registry_path.write_bytes((json.dumps(registry,indent=2)+"\n").encode())
    require(compact(json.loads(path.read_bytes())["replay"])==replay_bytes
            and compact(json.loads(path.read_bytes())["independent_exact_audit"])==audit_bytes,
            "stored receipts are not reversible")
    print("Q01_ARCHIVE_GENERATED_AND_ROUNDTRIPPED",json.dumps({"coefficients":60,"formula_volumes":6,
          "terms":sum(len(side) for row in r["coefficients"] for side in row["rational"].values()),
          "registry":str(registry_path)}))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("replay","audit","replay-log","audit-log","output"):
        parser.add_argument("--"+arg,required=True,type=Path)
    args=parser.parse_args()
    generate(args.output,args.replay.read_bytes(),args.audit.read_bytes(),
             args.replay_log.read_bytes(),args.audit_log.read_bytes())
