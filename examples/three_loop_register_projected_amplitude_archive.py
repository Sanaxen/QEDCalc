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
    "Q18":("e4ed4c0c517b8e9fa7c86fd1b09ef60fc6aba40b909c1ec6106a889c3b954c00",
           "934a5133be7f28e19407b609f10724db63ae144fde051b45682dde2c54af4feb"),
    "Q38":("9fbfc34ab83575ba1134ff45507b4cbb7f707b5e5592a835428cb78f9df1121c",
           "4cc187477ae396a992189e3f38d6d06594093b81f971e09be439ea8da77395c5"),
    "Q09":("ad8e0228069e48b598ecc61ea68fc2a94dfabf33422c18f82c4d135d9303ede8",
           "24c804fb22329724f0ec644e81b9e5086c5348fad7a2c7ffe32612563af1fe2a"),
    "Q49":("0712a1c2a5af9ea270c46cffd555a716d242d7c7f319edde3c7c618f242c1ddd",
           "f5f12de6ddbb06b5af865b4cc752cb69f6a5d671a0928591c9b7dc715f1e8d33"),
    "Q05":("4055bf920caaca53e5f5e8c5d9bca75f8f70767a6de78bdb052d7e0648ad83bf",
           "804baf03fcf6e39a57239ba2a9bc14f95e3b874402bbd0420116e55c00622d43"),
    "Q42":("79416eac7a7f736307d3bd46d9eded63c221d2407cf5ffb41c5daf84b9a8a878",
           "a2d3e39391bcd52c1b900ac7742c9888a0a7191c34a57de8d46a7c8a3eee62e1"),
    "Q22":("2f5ae196a13c80e3a68008bf88f95027d75051efdfcad93ced67bd2cca0d0eae",
           "7f1c0f8537b836d8256b1336ea99c9f38c9823e2d2dcf3f03d6a8b676b1294ed"),
    "Q25":("f3537b1c7de1171b0fce9f4ce8d1bcb64352e356b04202a7fd8e72a43a3121dc",
           "d1c3a1c6e8d4f42ebc9382b8210854f744f92a13d771adf5e45e438b078c78d6"),
    "Q07":("ae2d85a6ccc444807a0d68e7f7b8b278342463bec198c1f18b960ba16f890dd5",
           "88cc53c7c9f4a54571fe4a07550c8d347869484b3cd56d3e963e1f290636c872"),
    "Q47":("030140665713073f0407e4fca0e194c05636a86a09a5cbf458076bfcaeda0fe5",
           "9dd9338a26377411043b0139ce2f4985d2809f609741202d5bf5db2ef1aa3386"),
    "Q10":("5c0e22c356b7d87b45763fb01d3c5f26bfcf4ed7f5fb9235fae10110eb685bff",
           "a1f01a5ed5e67b32b59ea48615485074d912a6534ac3c5f1296101c8dd035038"),
    "Q50":("d68c027cc0be1350f7473f4caafbcef2da5feb62daf5689196b14a4ab5c72808",
           "03e8fad4195a155a180d916e130ab20a620a7d5d676c2d5f7a6f5f71464aa7b4"),
    "Q02":("c660b25c2066c7179bafad9ede58b1c27792fd5bb767dbd2020f75af052416c8",
           "b24b10131d2b2e7b360a009b772ec2cb4f839f48c1b1e4a9b16b2bb2790a3cd5"),
    "Q45":("d96fb10a52eb78e5a7ea8ca91eebdd0339ec3ade05d1a3ea26a6a57ca79decd9",
           "70a255078f5cb6bb2936b9db91afec9ea9753d6e80eb68cb5481b3008c8506a5"),
    "Q48":("6ae3e2ff809c29ae8d243a05d3e4035ad4525cb911e85a7058d2d58c843822fb",
           "92217b408b71efb33dc794509cc1bc5028381302ab9cef3a85b1a08ad2105677"),
    "Q01":("7d84f2f614735d3ccac6ebb575a3e9abaa98cfd01c901fe20da31ef39efff308",
           "82644ed5442ebdc2148ab53f1ecdf9b5efb8e66afa754c3c7f9bcabdc3938fa3"),
    "Q41":("317c492bff12d340ee1190fc127272a0df0d6b3271eda92ff38f7e6cb05fd824",
           "b9edbc1ab817ed15cb2754fe743a0861e8e942784851d67111858c148b57735f"),
    "Q08":("a4d2244017ad2f18aca6a254711675ace555fc523f214d236aa159c8cd5a3bcc",
           "63d7ffe10b896c4432830ae1a94b68eb2396b9d8a0d24dc53ab355f89fc82d83"),
}


def source_review(root,obj):
    """Bind the archived source rows to the registered scope and pinned source bytes."""
    from examples import three_loop_direct_family_batch as direct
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
    elif g in direct.PROFILES:
        review_direct_partner(root,obj,raw,field,definitions,topo)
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



def review_direct_partner(root,obj,raw,field,definitions,topo):
    """Replay an independently prepared partner's scalar-to-canonical map.

    Use a registered C receipt when available, otherwise the approved A receipt.
    No gamma trace, FORM evaluation or IBP solver is invoked during promotion.
    """
    from examples import three_loop_direct_family_batch as direct
    g=obj["diagram"];basis=obj["basis"];sources=obj["sources"]
    require(g in direct.PROFILES and len(raw)==4,"unsupported direct partner receipt")
    prep,cp,sc=map(json.loads,raw[1:]);sig=prep["signature"];fp=core.digest(sig)
    entry=batch.registry(root).get(g)
    if entry is not None:
        path=batch.REGISTRY.parent/(g+".json")
        rb=(root/path).read_bytes()
        expected=next(f["sha256"] for f in entry["files"] if f["path"]==path.as_posix())
        require(inv.sha(rb)==expected and entry["status"]=="REGISTERED_EXACT_PROJECTED_SCALAR_COEFFICIENTS",
                "registered C archive hash/status differs")
        ref=json.loads(rb);cr=ref["common_report"];binding=cr["signature"]["bindings"]
        require(ref["diagram_id"]==g and ref["basis"]==basis and ref["registry_promoted"] is True
                and inv.sha(formula.compact(cr))==entry["common_report_sha256"]==ref["common_report_sha256"],
                "registered direct partner C receipt mismatch")
        for rec in sources[1:]:
            require(binding["source_files"][rec["path"]]["sha256"]==rec["sha256"],"A/C checkpoint binding mismatch")
        require(fp==binding["preparation_fingerprint"] and sig==binding["preparation_signature"]
                and prep["scalar_term_count"]==binding["source_scalar_term_count"]
                and prep["canonical_target_count"]==binding["reuse_review"]["target_count"],"A/C source scope mismatch")
    else:
        # Approved A archives can be registered before C if reduction gaps
        # remain. Pin the reviewed payload and actual preparation code.
        require(g in direct.FAMILY_GROUPS.get(basis["family"],()),"missing expected registered C archive")
        for p in ("examples/three_loop_direct_family_batch.py","examples/three_loop_family_reduction_reuse.py"):
            raw_code=(root/p).read_bytes().replace(b"\r\n",b"\n")
            require(sig["code"][p] in (inv.sha(raw_code),inv.sha(raw_code.replace(b"\n",b"\r\n"))),
                    "unreviewed direct partner preparation code")
    require(prep["status"]=="DIRECT_FAMILY_DEMAND_READY" and prep["registry_promoted"] is False
            and prep["diagram"]==cp["diagram"]==sc["diagram"]==sig["diagram"]==g
            and cp["family"]==basis["family"] and fp==prep["fingerprint"]==cp["fingerprint"]==sc["fingerprint"]
            ==obj["provenance"]["preparation_fingerprint"] and sig["basis"]==basis
            and sig["formal_input"]==obj["formal_input"] and sig["symbols"]==obj["symbols"] and sig["points"]==obj["points"]
            and prep["canonical_projection_sha256"]==inv.sha(raw[2])
            and prep["scalar_projection_sha256"]==cp["scalar_sha256"]==inv.sha(raw[3])
            and core.digest(cp["rows"])==cp["rows_sha256"] and core.digest(sc["rows"])==sc["rows_sha256"]
            and prep["scalar_term_count"]==len(sc["rows"])
            and prep["canonical_target_count"]==len(cp["rows"]),
            "direct partner source scope mismatch")
    canonical=obj["sections"]["canonical"]["rows"]
    require([{"indices":r["indices"],"rational":r["rational"]} for r in canonical]==cp["rows"]
            and [{"indices":r["powers"],"rational":r["rational"]} for r in sc["rows"]]==obj["sections"]["scalar"]["rows"],
            "direct partner scalar/canonical row mismatch")
    profile=direct.PROFILES[g]
    tops={t["id"]:t for t in inv.read_json(root/inv.TOPOLOGIES)["diagrams"]}
    definition=definitions["families"][basis["family"]]
    atoms,_,registered,rules,mapped,seed,mapping=direct.transform(topo,tops[profile["representative"]],definition,profile)
    require(sig["profile"]==profile and sig["scalar_atoms"]==[str(x) for x in atoms]
            and obj["sections"]["scalar"]["coordinate"]["atoms"]==sig["scalar_atoms"]
            and sig["scalar_transform"]=={str(k):str(v) for k,v in rules.items()}
            and sig["raw_to_registered"]==list(mapping) and sig["seed"]==list(seed),
            "direct partner exact mapping changed")
    parts=[field.decode(r["rational"]).as_expr()*sp.prod(a**n for a,n in zip(atoms,r["powers"])) for r in sc["rows"]]
    mass={sp.Symbol("m2"):sp.Symbol("m")**2}
    expr=sp.expand(sp.Add(*parts).xreplace(rules).xreplace(mass))
    calculated,seed,mapping,sign=direct.direct.map_numerator(expr,atoms,[x.xreplace(mass) for x in mapped],
                             [x.xreplace(mass) for x in registered],definition["physical_count"],field)
    require(calculated==cp["rows"] and list(seed)==sig["seed"] and list(mapping)==sig["raw_to_registered"]
            and sign==sig["physical_sign"],"direct partner scalar-to-canonical exact replay mismatch")
    print("DIRECT_PARTNER_SOURCE_REPLAY_PASS",g,len(sc["rows"]),len(calculated),flush=True)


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
