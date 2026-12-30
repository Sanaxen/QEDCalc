"""Scope and bind the five additional raw-master discrepancies, no promotion."""
from pathlib import Path
import re
from examples.three_loop_stage5_legacy_evidence_review import (
    require, sha, read, configs, completed_log, reported_masters)
from three_loop import master_basis_api as api

NAME="three_loop_stage5_registry_master_inventory_1798621831785069300.json"
SHA="3270ac545bad0f96cf0a42ebb361f0735a966fc7b4ad1885713190bc849e1fc5"
SETTINGS={"Q12":(24,63,85,"r8s3d2"),"Q17":(23,61,90,"r8s3d2"),
          "Q18":(3,36,38,"r8s3d1"),"Q20":(1,38,39,"r8s3d1"),
          "Q22":(14,30,68,"r8s3d2")}

def candidate(record,short):
    old,n,count,seed=SETTINGS[short];family=short+"_full"
    require(record["status"]=="REGISTRY_MASTER_INVENTORY_NOT_PROMOTION"
            and record["registered_families"]==45 and record["registered_diagrams"]==72
            and not record["registry_mutated"] and not record["solver_executed"]
            and len(record["families"])==len({r["family"] for r in record["families"]})==45
            and {r["family"] for r in record["families"] if r["status"]=="RAW_SET_REVIEW_REQUIRED"}
            =={s+"_full" for s in SETTINGS},"Inventory identity")
    row=next(r for r in record["families"] if r["family"]==family)
    require(row["basis_id"]==short+"_final"+str(old) and row["registered_count"]==old
            and not row["errors"] and len(row["sources"])==1 and len(row["proofs"])==2
            and len(row["bound_results"])==3,"Inventory row scope")
    base=set(row["sources"][0]["masters"])
    require(len(base)==old,"Registered set count")
    sets=[]
    for b in row["bound_results"]:
        raw=b["files"]["masters"];final=b["files"]["masters.final"]
        extra=set(raw["extra"])
        require(not b["raw_alias_conflict"] and b["raw_final_comparable"]
                and raw["count"]==n and not raw["missing"] and len(extra)==n-old
                and extra==set(b["raw_outside_registered"])==set(b["raw_only_vs_final"])
                ==set(b["raw_outside_registered_and_mandatory"])
                and final["exact_set_match"] and final["count"]==old
                and b["mandatory_count"]==count,"Inventory axis sets")
        sets.append(base|extra)
    require(len(sets[0])==n and all(s==sets[0] for s in sets),"Raw sets differ")
    return row,base,sets[0]

def load_plan(e,short,record,spec):
    row,old,base=candidate(record,short)
    _,n,count,seed=SETTINGS[short];family=short+"_full"
    require(spec.family_id==family and spec.master_basis_id==row["basis_id"],"Registered identity")
    for name,h in row["evidence_sha256"].items():
        require(sha(e.pin(name))==h,"Inventory evidence changed: "+name)
    ready,proof=(read(e.pin(p)) for p in row["proofs"])
    require(ready["family"]==family and ready["proposed_master_basis_id"]==row["basis_id"]
            and e.pin(ready["proof_audit"])==e.pin(row["proofs"][1])
            and proof["family"]==family and proof["solver"]=="firefly"
            and proof["baseline_seed"]=="r8s3d0" and proof["candidate_envelope"]==seed
            and proof["audit_pass"] is True and proof["stable_under_one_axis_extensions"] is True
            and not proof["errors"] and proof["candidate_master_count"]==len(old),
            "Archived registration proof identity")
    require(e.masters(proof["candidate_master_file"],family)==old
            and e.masters(ready["master_basis_source"],family)==old,"Registered source mismatch")
    envelope=api.Seed(*(int(x) for x in re.fullmatch(r"r(\d+)s(\d+)d(\d+)",seed).groups()))
    axes={x.tag for x in envelope.one_axis_extensions()}
    require(len(proof["boundary_rows"])==3 and {b["seed"] for b in proof["boundary_rows"]}==axes,
            "Historical boundary seeds")
    expected_results={str(e.output/("kira_"+family.lower()+"_firefly_candidate_closure_r8s3d0_"+s)/"results"/family) for s in axes}
    require({str(Path(b["result"])) for b in row["bound_results"]}==expected_results,"Inventory project identity")
    targetset=None;cfg=None;boundaries=[]
    for b in sorted(proof["boundary_rows"],key=lambda x:x["seed"]):
        proj=e.output/("kira_"+family.lower()+"_firefly_candidate_closure_r8s3d0_"+b["seed"])
        require(Path(b["project"]).resolve()==proj.resolve() and b["stable"] is True
                and b["kira_completed"] is True and not b.get("error"),"Historical completion")
        result=proj/"results"/family
        require(e.masters(result/"masters",family)==base
                and e.masters(result/"masters.final",family)==old,"Actual boundary master lists")
        path=proj/"mandatory_candidate_closure_targets.txt"
        targets=e.masters(path,family)
        require(len(targets)==count and base<=targets and (targetset is None or targets==targetset),
                "Boundary target sets")
        require(e.pin(b["mandatory_file"])==e.pin(path),"Historical mandatory path")
        targetset=targets
        current_cfg=configs(e,proj)
        require(cfg is None or cfg==current_cfg,"Boundary configs disagree")
        cfg=current_cfg
        job=e.pin(proj/"jobs.yaml").read_text(encoding="utf-8-sig")
        require(family in job and path.name in job and "select_mandatory_list" in job
                and re.search(r"run_firefly:\s*true",job)
                and all(re.search(r"\b"+k+r":\s*"+v+r"\b",job)
                        for k,v in zip("rsd",re.fullmatch(r"r(\d+)s(\d+)d(\d+)",b["seed"]).groups())),
                "Historical job identity")
        log=e.pin(b["kira_log"])
        require(log.is_relative_to(proj.resolve()),"Log scope")
        txt=log.read_text(encoding="utf-8",errors="replace")
        require(completed_log(txt) and not (reported_masters(txt,family)-base),"Historical log scope")
        if (proj/"standard_guard_exit.json").is_file():
            g=read(e.pin(proj/"standard_guard_exit.json"))
            require(g["success"] and g["reason"]=="kira_exit" and g["kira_returncode"]==0,"Historical guard")
        boundaries.append({"seed":b["seed"],"project":str(proj),"target":str(path)})
    # A refined candidate-only historical boundary is not a substitute for
    # the earlier union. Include that original mandatory list as well.
    union_path=e.pin(proof["source_union_target_file"])
    union=e.masters(union_path,family)
    u=read(e.pin(proof["union_reduction_audit"]))
    require(u["family"]==family and u["solver"]=="firefly" and u["baseline_seed"]=="r8s3d0"
            and u["required_envelope"]==seed and u["audit_pass"] is True
            and e.pin(u["source_target_file"])==union_path
            and set(u["candidate_masters"])==old
            and len(union)==proof["union_target_count"]==u["mandatory_target_count"],
            "Historical original union identity")
    mandatory=targetset|union|base
    require(api.required_envelope(mandatory,floor=envelope)==envelope,
            "Original union exceeds historical envelope; review before running")
    require(all(all(v<=0 or spec.top_sector&(1<<i) for i,v in enumerate(api.parse_integral(k)[1]))
                for k in mandatory),"Target outside top sector")
    return {"family":family,"basis_id":row["basis_id"],"candidate_basis_id":short+"_final"+str(n),
            "seed":seed,"solver":"firefly","preferred":sorted(base),"residual":sorted(mandatory-base),
            "mandatory":sorted(mandatory),"reduce_sectors":[spec.top_sector],
            "config_source":Path(boundaries[0]["project"]).name,"candidate_union":True,
            "context":"full_historical_envelope","source_report_sha256":SHA,
            "historical_boundaries":boundaries,"historical_registered_masters":sorted(old),
            "historical_boundary_target_count":count,"historical_union_count":len(union),
            "historical_union_extra_count":len(union-targetset)}
