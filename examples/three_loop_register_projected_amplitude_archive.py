"""Reviewed promotion of exact pre-IBP projected scalar archives (never runs IBP)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import tempfile

import sympy as sp
from examples import three_loop_projected_amplitude_archive as a
from examples import three_loop_exact_coefficients as batch
from examples import three_loop_q41_coefficient_adapter as q41

inv,core,formula,require=a.inv,a.core,a.formula,a.require
STATUS="REGISTERED_EXACT_PROJECTED_AMPLITUDE"
DATA=Path("data/three_loop_projected_amplitudes")
DOC=Path("doc/three_loop_projected_amplitudes")
# Reviewed original payload/manifest byte receipts, not a general auto-approval.
APPROVED={
    "Q01":("7d84f2f614735d3ccac6ebb575a3e9abaa98cfd01c901fe20da31ef39efff308",
           "82644ed5442ebdc2148ab53f1ecdf9b5efb8e66afa754c3c7f9bcabdc3938fa3"),
    "Q41":("317c492bff12d340ee1190fc127272a0df0d6b3271eda92ff38f7e6cb05fd824",
           "b9edbc1ab817ed15cb2754fe743a0861e8e942784851d67111858c148b57735f"),
    "Q08":("a4d2244017ad2f18aca6a254711675ace555fc523f214d236aa159c8cd5a3bcc",
           "63d7ffe10b896c4432830ae1a94b68eb2396b9d8a0d24dc53ab355f89fc82d83"),
}


def source_review(root,obj):
    """Bind the archived source rows to the registered scope and pinned source bytes."""
    g=obj["diagram"]
    _,diagrams,definitions,catalogue,manifest=inv.load_scope(root)
    basis=diagrams[g]
    formal=next(x for x in manifest["files"] if x["diagram_id"]==g)
    topo=next(x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"] if x["id"]==g)
    sources=obj["sources"]
    raw=[a.source_bytes(x) for x in sources]
    normalized=raw[0].decode("utf-8").replace("\r\n","\n").replace("\r","\n").encode("utf-8")
    actual=inv.check_input(root,formal,topo)
    require(actual["status"]=="MATCH" and formal["sha256"]==inv.sha(normalized)
            ==obj["formal_input"]["sha256"] and sources[0]["path"]==actual["path"]
            and obj["basis"]==basis and obj["topology"]==topo
            and obj["sections"]["canonical"]["coordinate"]==definitions["families"][basis["family"]],
            "registered projection scope mismatch")
    generator=(root/"examples/three_loop_projected_amplitude_archive.py").read_bytes().replace(b"\r\n",b"\n")
    require(obj["provenance"]["archive_generator_sha256"] in (inv.sha(generator),inv.sha(generator.replace(b"\n",b"\r\n"))),
            "unreviewed candidate generator")
    field=core.ExactField(obj["symbols"],obj["points"])
    canonical=obj["sections"]["canonical"]["rows"]
    canonical_keys={tuple(r["indices"]) for r in canonical}
    if g in ("Q01","Q41"):
        c=next(c for c in catalogue["families"] if c["family"]==basis["family"])
        keys=tuple(inv.parse_key(k,basis["family"]) for k in c["masters"])
        ref=batch.reference_q01(root,basis,keys,batch.registry(root))["replay"]["signature"]
        require(obj["symbols"]==ref["symbols"] and obj["points"]==ref["points"]
                and obj["provenance"]["reference_archive_sha256"]==batch.Q01_ARCHIVE_SHA,
                "historical projection field mismatch")
        if g=="Q01":
            for rec,key in zip(sources[1:],("native","targets944")):
                require(all(rec[k]==ref["source_files"][key][k] for k in ("path","sha256")),
                        "Q01 historical source mismatch")
            require(len(sources)==3,"Q01 source count")
            pairs=[]
            for line in raw[1].decode("utf-8").splitlines():
                match=re.fullmatch(r"([Dmz0-9+*/() .-]+) \* I\(([-0-9, ]+)\)",line)
                require(match is not None,"invalid pinned native source row")
                expr,key=match.groups()
                require("." not in expr,"unexpected floating point source")
                pairs.append((inv.tuple12([int(x) for x in key.split(",")]),
                              sp.sympify(expr,locals={"D":field.symbols[0],"m":field.symbols[1],"z":field.symbols[2]})))
            targets={inv.parse_key(k,basis["family"]) for k in raw[2].decode("utf-8").splitlines()}
        else:
            require(len(sources)==3,"Q41 source count")
            receipt=q41.receipt(raw[1])
            require(receipt["signature"]["basis"]==basis and receipt["signature"]["formal_input"]==obj["formal_input"]
                    and receipt["signature"]["witness"]==obj["provenance"]["physical_mapping_witness"],
                    "Q41 source scope mismatch")
            pairs=q41.decode_native(raw[2],q41.NATIVE_SHA,q41.FP,field,910)
            targets={tuple(k) for k in receipt["canonical_targets"]}
        actual_native=[{k:v for k,v in r.items() if k!="numerator_powers"} for r in obj["sections"]["native"]["rows"]]
        require(a.rows_from_pairs(field,pairs)==actual_native and canonical_keys==targets,
                "native source coefficient/target replay mismatch")
    else:
        require(g=="Q08" and len(sources)==4,"Q08 source count")
        saved=root/"data/three_loop_coefficient_demands/Q08"
        require(raw[1]==(saved/"prepare_report.json").read_bytes() and raw[2]==(saved/"canonical_projection.json").read_bytes(),
                "Q08 registered preparation receipt mismatch")
        prep,cp,sc=map(json.loads,raw[1:])
        require(prep["fingerprint"]==cp["fingerprint"]==sc["fingerprint"]==obj["provenance"]["preparation_fingerprint"]
                and core.digest(prep["signature"])==prep["fingerprint"]
                and inv.sha(raw[2])==prep["canonical_projection_sha256"] and inv.sha(raw[3])==cp["scalar_sha256"]
                and core.digest(cp["rows"])==cp["rows_sha256"] and core.digest(sc["rows"])==sc["rows_sha256"]
                and prep["signature"]["basis"]==basis and prep["signature"]["formal_input"]==obj["formal_input"],
                "Q08 scalar/canonical source receipt mismatch")
        require([{"indices":r["indices"],"rational":r["rational"]} for r in canonical]==cp["rows"]
                and [{"indices":r["powers"],"rational":r["rational"]} for r in sc["rows"]]==obj["sections"]["scalar"]["rows"],
                "Q08 scalar/canonical row replay mismatch")


def promotion_files(candidate,manifest,raw,mraw):
    obj=json.loads(raw);g=obj["diagram"]
    require(APPROVED.get(g)==(inv.sha(raw),inv.sha(mraw)),"unapproved projection receipt")
    require(formula.compact(manifest)==mraw and manifest["diagram"]==g
            and manifest["fingerprint"]==obj["fingerprint"] and manifest["status"]==a.STATUS
            and manifest["registry_promoted"] is False
            and manifest["formula_roundtrip_matches"]==sum(manifest["counts"].values()),
            "ineligible projection candidate")
    require(set(candidate)=={f["path"] for f in manifest["files"]} and candidate[f"{g}.json"]==raw
            and all(inv.sha(candidate[f["path"]])==f["sha256"] for f in manifest["files"]),
            "projection candidate file mismatch")
    registered={**obj,"status":STATUS,"registry_promoted":True,
                "promotion":{"candidate_fingerprint":obj["fingerprint"],"candidate_json_sha256":inv.sha(raw),
                             "candidate_manifest_sha256":inv.sha(mraw),"candidate_manifest":manifest}}
    registered["fingerprint"]=core.digest({k:v for k,v in registered.items() if k!="fingerprint"})
    # Exact original candidate is recoverable, including its historical fingerprint.
    recovered={k:v for k,v in registered.items() if k!="promotion"}
    recovered.update(status=a.STATUS,registry_promoted=False,fingerprint=obj["fingerprint"])
    require(formula.compact(recovered)==raw,"promotion changed source payload")
    files={(DATA/f"{g}.json").as_posix():formula.compact(registered)}
    for name,value in candidate.items():
        if not name.endswith(".md"):
            continue
        if name==f"{g}.md":
            text=value.decode("utf-8")
            text=text.replace("Candidate; this is the projected scalar source sum, not master coefficients.",
                              "Registered; this is the projected scalar source sum, not master coefficients.",1)
            text=text.replace(f"]({g}.json)",f"](../../data/three_loop_projected_amplitudes/{g}.json)",1)
            require("Registered; this is" in text and "Machine-readable source and exact coefficients](../../data/" in text,
                    "unexpected archive index format")
            value=(text+f"\nReviewed candidate manifest SHA256: `{inv.sha(mraw)}`.\n").encode("utf-8")
        files[(DOC/name).as_posix()]=value
    entry={"diagram":g,"family":obj["basis"]["family"],"basis_id":obj["basis"]["basis_id"],
           "status":STATUS,"counts":manifest["counts"],"canonical_nonzero_count":manifest["canonical_nonzero_count"],
           "formula_roundtrip_matches":manifest["formula_roundtrip_matches"],"physical_normalization_reconciled":False,
           "candidate_json_sha256":inv.sha(raw),"candidate_manifest_sha256":inv.sha(mraw),
           "files":[{"path":k,"sha256":inv.sha(v)} for k,v in sorted(files.items())]}
    return files,entry


def stage(root,pairs,output):
    index=inv.read_json(root/a.REGISTRY)
    require(index["catalogue_sha256"]==inv.CATALOGUE_SHA and index["definitions_sha256"]==inv.DEFINITIONS_SHA
            and index["diagram_count"]==len(inv.EXPECTED_IDS)
            and index["registered_diagrams"]==len(index["entries"])==len({x["diagram"] for x in index["entries"]}),
            "projection registry mismatch")
    entries=list(index["entries"]);files={}
    require(not output.exists(),"promotion staging destination exists")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=".projection-promotion-") as tmp:
        tmp=Path(tmp)
        for raw,mraw in pairs:
            obj=json.loads(raw);g=obj["diagram"]
            require(g not in {x["diagram"] for x in entries} and APPROVED.get(g)==(inv.sha(raw),inv.sha(mraw)),
                    "unapproved or already registered diagram")
            source_review(root,obj)
            dest,manifest=a.materialize(obj,tmp/"candidates")
            require((dest/"manifest.json").read_bytes()==mraw,"regenerated manifest mismatch")
            generated,entry=promotion_files({f["path"]:(dest/f["path"]).read_bytes() for f in manifest["files"]},
                                            manifest,raw,mraw)
            require(not set(files)&set(generated),"duplicate file path")
            files.update(generated);entries.append(entry)
            print("PROJECTED_ARCHIVE_PROMOTION_REVIEW_PASS",g,len(generated),flush=True)
        require(len(entries)<=index["diagram_count"],"projection registry overflow")
        files[a.REGISTRY.as_posix()]=(json.dumps({**index,"registered_diagrams":len(entries),
            "entries":sorted(entries,key=lambda e:e["diagram"])},ensure_ascii=False,indent=2)+"\n").encode("utf-8")
        tree=tmp/"tree";tree.mkdir()
        for name,raw in files.items():
            dest=tree/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
            require(dest.read_bytes()==raw,"promotion write mismatch")
        tree.rename(output)
    return files


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--pair",nargs=2,type=Path,action="append",required=True)
    args=p.parse_args()
    files=stage(a.ROOT,[(r.read_bytes(),m.read_bytes()) for r,m in args.pair],args.output)
    print("PROJECTED_ARCHIVE_PROMOTION_STAGED",len(files),flush=True)
