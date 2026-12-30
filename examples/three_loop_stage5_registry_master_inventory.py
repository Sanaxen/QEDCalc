"""Read-only inventory of registered master sources and raw/final Kira lists.

Flags omissions for investigation, not automatic promotion or global independence.
Only explicit stable audit/ready references bind provenance; exploratory projects
are deliberately not treated as registration evidence.
"""
from collections import Counter
from pathlib import Path
import time
import json
from examples.three_loop_stage5_legacy_evidence_review import Evidence, compare, require
from three_loop import master_basis_api as api

SOURCE_FIELDS = ("master_basis_source", "candidate_master_file", "baseline_master_source",
                 "masters_final", "master_copy", "candidate_master_copy", "master_source")
TARGET_NAMES = ("mandatory_candidate_closure_targets.txt", "mandatory.txt")
CORRECTIONS = {"Q02_full":31, "Q05_full":31, "Q07_full":30, "Q09_full":32}
# Already individually reviewed, not reclassified by obsolete historical exports.
RECEIPTS = {
    "Q01_full":("three_loop_stage5_legacy_residual_q01_firefly_1798619760727154600.json","df37a227f81acca84e618f09646c8559e8887e7bb00041977d92c08554607a53"),
    "Q02_full":("three_loop_stage5_legacy_full_master_q02_1798608862288418000.json","d5a355a2c5de04a1832177420470797349f7b413d62cb3c38f99511ba9b759fa"),
    "Q05_full":("three_loop_stage5_legacy_full_master_q05_composite_1798614256932231900.json","632eff478b93a87846c213874b838dd68dabb686f917dfa6fc3b749aa3d2ce6f"),
    "Q07_full":("three_loop_stage5_legacy_full_master_q07_firefly_1798615840091952100.json","663a48d6d976dd587e3a1cf39f16632a23372776ff674dd7cd9e9b1628d865ec"),
    "Q09_full":("three_loop_stage5_legacy_full_master_q09_firefly_1798617318604224400.json","9597b0c8459ac77b2650b3d24eb0306d84905dd7f84b7d9122ce3f99120687a7"),
}
for family in ("Q08_full","Q10_full"):
    RECEIPTS[family]=("three_loop_stage5_legacy_evidence_review_1798608209356247500.json","3d9aaa00199099740b565ca083a54b56d1c9b668cb56ab12cfb24b2d91f10901")
REVIEWED = {"Q01_full","Q02_full","Q05_full","Q07_full","Q08_full","Q09_full","Q10_full",
            "VP03_full","VP05_full"}

def basis_count(family, basis):
    prefix = family.removesuffix("_full")+"_final"
    require(isinstance(basis,str) and basis.startswith(prefix)
            and basis[len(prefix):].isdigit(), "Invalid registered basis: "+str(basis))
    return int(basis[len(prefix):])

def stable_references(a, family, basis, n):
    if a.get("family") != family or a.get("audit_pass") is not True:
        return False
    if a.get("stage") == "master_basis_promotion_ready":
        return a.get("proposed_master_basis_id")==basis and a.get("master_count")==n
    if a.get("stable_under_one_axis_extensions") is not True or a.get("errors"):
        return False
    return a.get("candidate_master_count",a.get("baseline_master_count"))==n

def inspect_pair(e, result, family, base, mandatory=None):
    files={}
    sets={}
    for name in ("masters","master","masters.final"):
        p=result/name
        if p.is_file():
            values=e.masters(p,family)
            sets[name]=values
            files[name]={"path":str(p), **compare(base,values)}
    raw=sets.get("masters",sets.get("master"))
    final=sets.get("masters.final")
    conflict="masters" in sets and "master" in sets and sets["masters"]!=sets["master"]
    omitted = sorted(raw-final) if raw is not None and final is not None else []
    outside = sorted(raw-base) if raw is not None else []
    return {"result":str(result), "files":files, "raw_alias_conflict":conflict,
            "raw_only_vs_final":omitted,"raw_outside_registered":outside,
            "raw_missing_registered":sorted(base-raw) if raw is not None else None,
            "mandatory_count":len(mandatory) if mandatory is not None else None,
            "raw_outside_registered_and_mandatory":sorted(set(outside)&mandatory) if mandatory is not None else None,
            "raw_final_comparable":raw is not None and final is not None}

def inspect_family(e, family, basis, audit_paths, ready=None):
    n=basis_count(family,basis)
    row={"family":family,"basis_id":basis,"registered_count":n,"sources":[],
         "proofs":[],"bound_results":[],"errors":[]}
    if family in REVIEWED:
        try:
            if family in RECEIPTS:
                name,h=RECEIPTS[family]
                e.pin(e.audit/name)
                require(e.pins["output/three_loop_integral_family_audit/"+name]==h,
                        "Reviewed receipt hash mismatch")
            else:
                name,status = (("three_loop_vp03_operational_review_verified.json","VP03_OPERATIONAL_REVIEW_VERIFIED")
                               if family=="VP03_full" else
                               ("three_loop_vp05_registration_verified.json","VP05_REGISTRATION_VERIFIED"))
                a=e.json(name)
                require(a.get("status")==status and a.get("family")==family and a.get("basis_id")==basis,
                        "VP operational receipt identity mismatch")
            row.update(status="INDIVIDUALLY_REVIEWED",correction_candidate_count=CORRECTIONS.get(family,n),
                       reviewed_receipt=name)
        except (ValueError,OSError,KeyError,TypeError) as exc:
            row.update(status="PROVENANCE_REVIEW_REQUIRED",errors=[str(exc)])
        return row
    refs=[]
    if ready is not None and ready.is_file():
        try:
            a=e.json(ready.name)
            require(stable_references(a,family,basis,n),"Ready identity mismatch")
            proof=e.pin(a["proof_audit"])
            b=json.loads(proof.read_text(encoding="utf-8-sig"))
            require(stable_references(b,family,basis,n),"Ready proof identity mismatch")
            refs=[(ready,a),(proof,b)]
        except (ValueError,KeyError,OSError,TypeError) as exc:
            row["errors"].append("Ready: "+str(exc))
    else:
        for p in audit_paths:
            try:
                a=json.loads(p.read_text(encoding="utf-8-sig"))
                if isinstance(a,dict) and stable_references(a,family,basis,n):
                    e.pin(p)
                    refs.append((p,a))
            except (ValueError,OSError,TypeError) as exc:
                row["errors"].append(str(p)+": "+str(exc))
    sources={}
    boundaries=[]
    for p,a in refs:
        row["proofs"].append(str(p))
        for key in SOURCE_FIELDS:
            if isinstance(a.get(key),str):
                try:
                    src=e.pin(a[key]);values=e.masters(src,family)
                    require(len(values)==n,"Master source count mismatch: "+str(src))
                    sources[str(src)]=values
                except (ValueError,OSError,TypeError) as exc:
                    row["errors"].append(str(exc))
        for b in a.get("boundary_rows",[]):
            if isinstance(b,dict) and b.get("stable") is True:
                if not b.get("project") and not b.get("masters_final") and a.get("boundary_solver") in ("ordinary","firefly","masters"):
                    solver=a["boundary_solver"];seed=b["seed"]
                    copy=e.audit/f"{family.lower()}_{solver}_{seed}_masters.txt"
                    try:
                        values=e.masters(copy,family)
                        require(len(values)==n,"Boundary copy count differs: "+str(copy))
                        sources[str(copy)]=values
                        suffix="" if solver=="ordinary" else "_"+solver
                        project=e.output/f"kira_{family.lower()}{suffix}_{seed}"
                        if project.is_dir():
                            b={**b,"project":str(project)}
                    except (ValueError,OSError,TypeError) as exc:
                        row["errors"].append(str(exc))
                boundaries.append(b)
    unique={tuple(sorted(v)) for v in sources.values()}
    row["sources"]=[{"path":p,"count":len(v),"masters":sorted(v)} for p,v in sources.items()]
    if len(unique)!=1:
        row["status"]="SOURCE_MISSING_OR_CONFLICT"
        return row
    base=set(next(iter(unique)))
    seen=set()
    for path in sources:
        p=Path(path)
        if p.name in ("masters","master","masters.final") and p.parent.name==family:
            boundaries.append({"project":str(p.parent.parent.parent),"masters_final":str(p)})
    for b in boundaries:
        try:
            if isinstance(b.get("project"),str):
                project=Path(b["project"]).resolve(strict=True)
                require(project.is_relative_to(e.output.resolve()),"Project outside output")
                result=project/"results"/family
            elif isinstance(b.get("masters_final"),str):
                p=e.pin(b["masters_final"])
                require(p.name in ("masters","master","masters.final") and p.parent.name==family,
                        "Boundary master source not in result directory")
                result=p.parent;project=result.parent.parent
            else:
                row["errors"].append("Boundary has no project/master path: "+str(b.get("seed")))
                continue
            if result in seen:continue
            seen.add(result)
            # Only lists explicitly used for candidate/mandatory context.
            targets=[e.masters(project/name,family) for name in TARGET_NAMES if (project/name).is_file()]
            require(not targets or all(t==targets[0] for t in targets),"Conflicting mandatory lists")
            row["bound_results"].append(inspect_pair(e,result,family,base,targets[0] if targets else None))
        except (ValueError,OSError,TypeError,KeyError) as exc:
            row["errors"].append(str(exc))
    results=row["bound_results"]
    if any(r["raw_alias_conflict"] or r["raw_outside_registered"] or r["raw_missing_registered"] or
           (r["files"].get("masters.final") or {}).get("extra") for r in results):
        row["status"]="RAW_SET_REVIEW_REQUIRED"
    elif row["errors"] or not results or any(not r["files"] for r in results):
        row["status"]="PROVENANCE_REVIEW_REQUIRED"
    elif any("masters" not in r["files"] and "master" not in r["files"] for r in results):
        row["status"]="RAW_LIST_NOT_AVAILABLE"
    else:
        row["status"]="BOUND_RAW_INVENTORY_NO_EXTRA"
    return row

def main():
    from examples import three_loop_master_basis_batch_controller as c
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop.master_basis_batch import atomic_json
    with c._controller_lock():
        no_wsl_solver_or_guard()
        c._cache_registry_once()
        _,a=api._global_registry()
        registry=a["canonical_registry"]
        require(len(registry)==45 and sum(len(v["confirmed_diagrams"]) for v in registry.values())==72
                and not c._load_deferred()["active"],"Registry/ledger scope")
        rows=[]
        for family,entry in sorted(registry.items()):
            e=Evidence(c.ROOT)
            paths=sorted(c.AUDIT_DIR.glob("three_loop_"+family.lower()+"*_audit.json"))
            # Historical audit names may have the short family without _full.
            paths=sorted(set(paths)|set(c.AUDIT_DIR.glob("three_loop_"+family.removesuffix("_full").lower()+"_*_audit.json")))
            row=inspect_family(e,family,entry["master_basis_id"],paths,c._promotion_ready_path(family))
            e.unchanged()
            row["evidence_sha256"]=e.pins
            rows.append(row)
            print("REGISTRY_MASTER_INVENTORY",family,row["status"],
                  "sources",len(row["sources"]),"projects",len(row["bound_results"]),flush=True)
        counts=dict(Counter(r["status"] for r in rows))
        report=c.AUDIT_DIR/("three_loop_stage5_registry_master_inventory_"+str(time.time_ns())+".json")
        atomic_json(report,{"status":"REGISTRY_MASTER_INVENTORY_NOT_PROMOTION","families":rows,
                           "counts":counts,"registered_families":45,"registered_diagrams":72,
                           "registry_mutated":False,"solver_executed":False,
                           "global_independence_proven":False})
        print("REGISTRY_MASTER_INVENTORY_COUNTS",json.dumps(counts),flush=True)
        print("REGISTRY_MASTER_INVENTORY_REPORT",str(report),flush=True)

if __name__=="__main__":main()
