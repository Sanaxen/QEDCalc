"""Explicit reviewed promotion of common exact coefficient archive candidates.

Produces a staging tree for repository review, never mutates official paths.
Review pins the original report and the independently regenerated manifest.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from examples import three_loop_exact_coefficients as batch
from three_loop import exact_coefficient_archive as archive

require=archive.require
STATUS="REGISTERED_EXACT_PROJECTED_SCALAR_COEFFICIENTS"
# Explicit reviewed host receipts, not an automatic promotion of any report.
APPROVED={"Q18":("041e1dcea77501b556f1665034286c7fc3e3455d01bb4d37d8e39c4359f24b31",
                 "703a8d59ea771ca4e1073b890870a9c98884b5a07719380c55677ea51547970d"),
          "Q38":("4fde83e584fa3bbee0ef8e53940f71b80aa5ffc8ea5a69b5329d475d9f680957",
                 "7da178c8dae48c0a08e804f08ec29917be944834d683a402a89204c07aed67e9"),
          "Q09":("f81de1e9ca78089cf8d68358ed8b924edb2645f89ff4842c127d672237c96b82",
                 "74fbb651dd8a4819610d9f8347c306acdb980bb4248b01272840530bbba37829"),
          "Q49":("14df7943b77cd6104a38355127863043857a970c51723c906e5075cea20d6571",
                 "853e2df00f808b8a0a6bd2fb58a8059153237091421c2dcfae71b53765b66537"),
          "Q05":("51ce36feaf1fd63e4cc1b78d6b885b51c5e1def1fc67447956da99d9dae30a85",
                 "701a3fde1f640caee848cd5be6aa41a65b19a9f6acb1fee7362e1edd8ae58da2"),
          "Q42":("da9c0ee8bffe69c1a02a903900f76cca9c5c47c1568f53518f1ba3d391a7ed02",
                 "22d5cbcab870cd7ba0daefae57d6aa7caa9ecbc3909ef16a214c2e159f209fa4"),
          "Q22":("8f157bf5834d5e1038eebcb2e51319415f364f0337a07a05d3a7128267e283e5",
                 "12e51738d8d0af5a12ffab91775d70ab9c8d5c96f544b04eb914d3ddf0a2b50d"),
          "Q25":("ee68008a3f3c34054fa28ffcf28fcac2ffc642df2890c10c487a510a0c137fe0",
                 "649821eb3065707951e0844c640cf62992904973ba987efcf0b06d7690954391"),
          "Q07":("3e9fb91cdeb7daf323a78ccceb8e5eba395f44dc28342d05d39bfc4244b1bf93",
                 "41c6f392476fdb43ceeb037892461aba45f48bf58aa212886c2ef88ae0de4a68"),
          "Q47":("e68279ca1514bdef9385cf1a9d5822233276db1c001ccd29e698857dfe856720",
                 "91b6b737e5776625d230480832c2e6ecd2be1ea256dc9a3c5353bc261c077011"),
          "Q10":("57bbe5ca39236a5f9bbd933e526da310aefa5e9d5bd6e1b556afc28a6e38e4fd",
                 "798e69285c1bfd4485ad17f342d728e9c62e5350a6271a920628ab23f86336f9"),
          "Q50":("461df80f14cd8289eccc5c82874d95ec1b05af0030ed332a851fc12555277692",
                 "f48bfeac6e26dec7f913472c9976d30a041194b7ae5a63b7ba7f386c0d81f241"),
          "Q02":("58d7b0426da597e0740f8ec9c06285cbe824cbf9d5b3a07c3dccbe22a4a6ae8c",
                 "2149e429fe1770e7e96222a4d3f71094944280a453926c89324ed3321a07b8c5"),
          "Q45":("c8aeb7052dddc3565982a2e37d8d36e18334486491eff3d964250abb00530d2f",
                 "638a0730b2c7812d73185afdfb12ec237e062e1fbcd5c7a855c5b9660180cad3"),
          "Q48":("9b19e2015e86e1265c987ee7f08cfd28fbe09bd6969f235a5d7b7dcbaa9ff5ad",
                 "6aaeba725160f734a3b04c6c076351185d913663d546cd7a0dff05e87bf1665b"),
          "Q08":("7988f14c7f430f86b244086bf908d9aaf7671805a7ce28e95ff2d743a19d52d0",
                 "ccbbb18882727d44ef83fae9a8f2d38c10261a8acbb857bfc92b12fd3d7bc9aa"),
          "Q41":("f035a89e07ca3db44dcfbaeff0d10ab6c1b067467881e8863e5843c27934f40f",
                 "36b275fa2e247f0cfc12514fb074c60127596eb9284be405c1c38510cd6f6ecc")}


def promotion_files(candidate,manifest,index,report_raw,manifest_raw):
    g=manifest["diagram"]
    report=json.loads(report_raw)
    require(archive.compact(manifest)==manifest_raw and manifest["report_sha256"]==archive.sha(report_raw),
            "manifest/report binding mismatch")
    require(manifest["status"]=="AUDITED_EXACT_COEFFICIENT_ARCHIVE_CANDIDATE"
            and report["status"]=="COMMON_EXACT_COEFFICIENT_AUDITED_PENDING_ARCHIVE"
            and manifest["registry_promoted"] is False and report["registry_promoted"] is False
            and manifest["coefficient_count"]==manifest["exact_matches"]==manifest["formula_roundtrip_matches"],
            "candidate not eligible for promotion")
    require(index["registered_diagrams"]==len(index["entries"])
            and index["registered_slots"]==sum(x["coefficient_slots"] for x in index["entries"])
            and g not in {x["diagram"] for x in index["entries"]},"registry conflict")
    require(set(candidate)=={x["path"] for x in manifest["files"]},"candidate file set mismatch")
    for f in manifest["files"]:
        require(archive.sha(candidate[f["path"]])==f["sha256"],"candidate file mismatch")
    obj=json.loads(candidate[f"{g}.json"])
    require(obj["diagram_id"]==g==report["diagram"] and obj["basis"]["family"]==manifest["family"]
            and archive.compact(obj["common_report"])==report_raw and obj["registry_promoted"] is False,
            "candidate JSON scope mismatch")
    obj.update(status=STATUS,registry_promoted=True,
               promotion={"candidate_manifest_sha256":archive.sha(manifest_raw),"candidate_manifest":manifest,
                          "scope":"reviewed host audited source-sum coefficient archive; physical normalization pending"})
    files={f"data/three_loop_master_coefficients/{g}.json":archive.compact(obj)}
    for name,raw in candidate.items():
        if name.endswith(".md"):
            if name==f"{g}.md":
                text=raw.decode("utf-8")
                text=text.replace("exact master coefficient candidate","registered exact master coefficients",1)
                text=text.replace("Not an official registration, independent IBP derivation, or physical normalization proof.",
                                  "Registered projected scalar coefficients; not an independent IBP derivation or physical normalization proof.",1)
                text=text.replace(f"[Machine-readable candidate]({g}.json)",
                                  f"[Machine-readable registered data](../../data/three_loop_master_coefficients/{g}.json)",1)
                require("registered exact master coefficients" in text and "Machine-readable registered data" in text,
                        "unexpected candidate index format")
                text+=f"\nReviewed candidate manifest SHA256: `{archive.sha(manifest_raw)}`.\n"
                raw=text.encode("utf-8")
            files[f"doc/three_loop_master_coefficients/{name}"]=raw
    entry={"diagram":g,"family":manifest["family"],"basis_id":manifest["basis_id"],"status":STATUS,
           "coefficient_slots":manifest["coefficient_count"],"nonzero":report["nonzero_count"],
           "physical_normalization_reconciled":False,
           "independent_exact_audit_sha256":archive.sha(archive.compact(report["independent_audits"])),
           "independent_exact_audit_format":"common_report.independent_audits compact UTF-8 JSON",
           "common_report_sha256":archive.sha(report_raw),
           "candidate_manifest_sha256":archive.sha(manifest_raw),
           "files":[{"path":path,"sha256":archive.sha(raw)} for path,raw in sorted(files.items())]}
    new={**index,"registered_diagrams":index["registered_diagrams"]+1,
         "registered_slots":index["registered_slots"]+entry["coefficient_slots"],
         "entries":sorted(index["entries"]+[entry],key=lambda x:x["diagram"])}
    require(new["registered_slots"]<=new["coefficient_slots"] and new["registered_diagrams"]<=new["diagram_count"],
            "registry exceeds scope")
    files[batch.REGISTRY.as_posix()]=(json.dumps(new,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
    return files


def stage(root,report_raw,manifest_raw,output):
    report=json.loads(report_raw);g=report["diagram"]
    require(APPROVED.get(g)==(archive.sha(report_raw),archive.sha(manifest_raw)),
            "report/manifest pair not explicitly reviewed")
    dest,m=batch.archive_report(root,report_raw,archive.sha(report_raw))
    require((dest/"manifest.json").read_bytes()==manifest_raw,"regenerated candidate manifest differs")
    candidate={x["path"]:(dest/x["path"]).read_bytes() for x in m["files"]}
    batch.registry(root)
    index=batch.inv.read_json(root/batch.REGISTRY)
    files=promotion_files(candidate,m,index,report_raw,manifest_raw)
    require(not output.exists(),"promotion staging destination exists")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=".promotion-") as tmp:
        tree=Path(tmp)/"tree";tree.mkdir()
        for path,data in files.items():
            target=tree/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        for path,data in files.items():
            require((tree/path).read_bytes()==data,"promotion staging write mismatch")
        tree.rename(output)
    return files


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path);p.add_argument("manifest",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    files=stage(batch.ROOT,args.report.read_bytes(),args.manifest.read_bytes(),args.output)
    print("COMMON_ARCHIVE_PROMOTION_STAGED",json.dumps({"files":len(files),"output":str(args.output)}))
