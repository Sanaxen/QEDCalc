"""Review approved Q08 demand and historical Kira artifacts; prepare only.

No solver, database query, or write inside historical projects. A fresh
mandatory-target Kira/FORM job is staged separately, not executed.
"""
from __future__ import annotations

import json
from pathlib import Path
import os
import sys
import tempfile

from examples import three_loop_coefficient_inventory as inv
from three_loop import exact_master_coefficient_api as core

G,F="Q08","Q08_full"
FP="acfbb495dea620bc85d68fbeaa523792e711fa748bcf8695b79c0540c2aaab80"
REPORT_SHA="0e2e3b78e08a73dcf5e80a51f0058313b9f64794a59491c3201ce694f651910e"
CANONICAL_SHA="47a938a28d056d14970de36330a7724ee623ae28e535ee093df126fbedbe1a85"
PREP=Path("output/three_loop_coefficient_prepare")/G/FP
OUT=Path("output/three_loop_q08_reduction_review")/FP
TARGET_FILE="q08_exact207_plus_registered12_targets"
require=inv.require


def target_bytes(keys):
    return "".join(F+"["+",".join(map(str,k))+"]\n" for k in sorted(keys)).encode("ascii")


def metrics(key):
    return (sum(max(x,0) for x in key),sum(max(-x,0) for x in key),
            sum(max(x-1,0) for x in key))


def approved(root,report_raw,canonical_raw):
    require(inv.sha(report_raw)==REPORT_SHA and inv.sha(canonical_raw)==CANONICAL_SHA,
            "Q08 approved receipt byte hash mismatch")
    r,c=json.loads(report_raw),json.loads(canonical_raw)
    sig=r["signature"]
    families,diagrams,definitions,catalogue,manifest=inv.load_scope(root)
    basis=diagrams[G];definition=definitions["families"][F]
    require(r["status"]=="Q08_CANONICAL_DEMAND_READY_REDUCTION_REVIEW_REQUIRED"
            and r["fingerprint"]==c["fingerprint"]==core.digest(sig)==FP
            and r["diagram"]==c["diagram"]==sig["diagram"]==G
            and r["family"]==c["family"]==F and r["basis_id"]==basis["basis_id"]
            and sig["basis"]==basis and r["master_count"]==12
            and r["scalar_term_count"]==192 and r["canonical_target_count"]==207
            and r["canonical_projection_sha256"]==CANONICAL_SHA
            and c["rows_sha256"]==core.digest(c["rows"])
            and all(r[x] is False for x in ("exact_reduction_coverage_verified",
                    "coefficient_synthesis_performed","registry_promoted","physical_normalization_reconciled")),
            "Q08 approved receipt scope mismatch")
    topo=next(x for x in inv.read_json(root/inv.TOPOLOGIES)["diagrams"] if x["id"]==G)
    formal=next(x for x in manifest["files"] if x["diagram_id"]==G)
    formal_now=inv.check_input(root,formal,topo)
    require(all(formal_now[k]==sig["formal_input"][k] for k in ("path","sha256","status"))
            and formal_now["status"]=="MATCH"
            and inv.sha(inv.read_bytes(root/inv.TOPOLOGIES))==sig["topologies_sha256"],
            "Q08 formal graph binding mismatch")
    keys=[inv.tuple12(x["indices"]) for x in c["rows"]]
    require(keys==sorted(set(keys)) and len(keys)==207
            and [list(k) for k in keys]==r["canonical_targets"]
            and inv.sha(target_bytes(keys))==r["canonical_targets_sha256"],"Q08 target mismatch")
    field=core.ExactField(sig["symbols"],sig["points"])
    for row in c["rows"]:
        v=field.decode(row["rational"])
        require(bool(v),"zero canonical demand")
        for p in field.points:
            field.residue(v,p)
    masters={inv.parse_key(x,F) for x in next(x for x in catalogue["families"] if x["family"]==F)["masters"]}
    require(len(masters)==12 and len(set(keys)&masters)==4 and definition["top_sector"]==127
            and all(all(x<=0 for x in k[7:]) for k in set(keys)|masters),"Q08 target/master scope mismatch")
    return r,c,set(keys),masters,definition,definitions["kinematics_yaml"]


def config_yaml(definition):
    lines=['integralfamilies:',f'  - name: "{F}"','    loop_momenta: [k, l, r]',
           f'    top_level_sectors: [{definition["top_sector"]}]','    propagators:']
    for p in definition["propagators"]:
        mass='0' if p["mass"]=="0" else json.dumps(p["mass"])
        lines.append(f'      - [{json.dumps(p["momentum"])}, {mass}]')
    return "\n".join(lines)+"\n"


def normalized_yaml_bytes(raw):
    """Only tolerate LF/CRLF checkout differences, not YAML semantic variants."""
    return raw.replace(b"\r\n",b"\n")


def compare_config(project,definition,kinematics):
    # The generated Q08 configuration is byte-identical to the registered
    # source configuration. Match those authoritative bytes rather than add
    # a third-party YAML parser or silently accept unknown YAML structures.
    cfg=project/"config/integralfamilies.yaml";kin=project/"config/kinematics.yaml"
    expected=config_yaml(definition).encode("utf-8")
    require(inv.sha(expected)==definition["source_config_sha256"],
            "generated Q08 configuration differs from registered source pin")
    return (normalized_yaml_bytes(inv.read_bytes(cfg))==expected
            and normalized_yaml_bytes(inv.read_bytes(kin))==kinematics.encode("utf-8"))


def inspect_project(root,record,definition,kinematics,keys,masters):
    project=root/record["project"];result=root/record["result_dir"]
    out={"project":record["project"],"exists":project.is_dir(),"config_match":False,"config_match_mode":"REGISTERED_BYTES_LF_NORMALIZED",
         "runtime_files":[],"runtime_scan_truncated":False,"master_lists":[],"form_reviews":[]}
    if not project.is_dir():
        return out
    try:
        out["config_match"]=compare_config(project,definition,kinematics)
    except (OSError,ValueError,TypeError,KeyError,ImportError) as exc:
        out["config_error"]=str(exc)
    # Bounded metadata-only inventory. No database reads and no symlink traversal.
    visited=0
    for directory,dirs,files in os.walk(project,followlinks=False):
        p=Path(directory);depth=len(p.relative_to(project).parts)
        dirs[:]=sorted(d for d in dirs if not (p/d).is_symlink()) if depth<5 else []
        if p.is_symlink():
            continue
        for name in sorted(files):
            f=p/name
            if f.is_symlink():
                continue
            visited+=1
            if visited>20000:
                out["runtime_scan_truncated"]=True
                break
            if (name in ("kira","id2int","masters","masters.final","master") or
                    f.suffix.lower() in (".db",".sqlite",".sqlite3",".inc",".yaml",".log",".gz")
                    or "database" in name.lower()):
                out["runtime_files"].append(inv.path_record(root,f))
        if out["runtime_scan_truncated"]:
            break
    for name in ("masters","masters.final","master"):
        p=result/name
        if p.is_file() and not p.is_symlink():
            try:
                found=inv.key_file(p,F,allow_kira_comment=True)
                out["master_lists"].append({"name":name,"count":len(found),"matches_registered":found==masters,
                                            "missing":[list(k) for k in sorted(masters-found)],
                                            "extra":[list(k) for k in sorted(found-masters)]})
            except (OSError,ValueError,TypeError) as exc:
                out["master_lists"].append({"name":name,"error":str(exc)})
    for f in sorted(result.glob("*.inc")):
        if f.is_symlink() or not f.is_file():
            continue
        row=inv.path_record(root,f)
        try:
            require(out["config_match"],"config not verified")
            require(f.stat().st_size<=inv.MAX_READ,"FORM exceeds bounded review size")
            row.update(inv.audit_form_graph(f,F,masters,keys))
            row["sha256"]=inv.sha(inv.read_bytes(f))
        except (OSError,ValueError,TypeError,KeyError) as exc:
            row["review_error"]=str(exc)
        out["form_reviews"].append(row)
    return out


def staged_files(definition,kinematics,keys,masters):
    mandatory=keys|masters
    maxima=tuple(max(metrics(k)[i] for k in mandatory) for i in range(3))
    require(maxima==(9,2,2),"approved envelope differs")
    # Preserve historical s=3 margin; r/d expanded to include actual demand.
    job=f"""jobs:
  - reduce_sectors:
      reduce:
        - {{topologies: [{F}], sectors: [127], r: 9, s: 3, d: 2}}
      select_integrals:
        select_mandatory_list:
          - [{F},{TARGET_FILE}]
      run_symmetries: true
      run_initiate: true
      run_triangular: false
      run_back_substitution: false
      run_firefly: true
  - kira2form:
      target:
        - [{F},{TARGET_FILE}]
"""
    return {"config/integralfamilies.yaml":config_yaml(definition).encode(),
            "config/kinematics.yaml":kinematics.encode(),"jobs.yaml":job.encode(),
            TARGET_FILE:target_bytes(mandatory)},maxima


def write_immutable(root,files):
    if root.exists():
        for name,data in files.items():
            p=root/name
            require(p.is_file() and not p.is_symlink() and p.read_bytes()==data,"existing candidate conflict: "+name)
        return
    root.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        stage=Path(tmp)/"candidate";stage.mkdir()
        for name,data in files.items():
            p=stage/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        stage.rename(root)


def main(root=inv.ROOT):
    r,c,keys,masters,definition,kin=approved(root,inv.read_bytes(root/PREP/"prepare_report.json"),
                                              inv.read_bytes(root/PREP/"canonical_projection.json"))
    require(inv.sha(inv.read_bytes(root/PREP/"canonical_targets.txt"))==r["canonical_targets_sha256"],
            "actual target file mismatch")
    scalar=root/PREP/"scalar_projection.json"
    require(inv.sha(inv.read_bytes(scalar))==c["scalar_sha256"],"scalar checkpoint hash mismatch")
    reviews=[inspect_project(root,x,definition,kin,keys,masters) for x in r["existing_project_candidates"]]
    files,maxima=staged_files(definition,kin,keys,masters)
    coverage=any(f.get("closure") is True for p in reviews for f in p["form_reviews"])
    # An executable-looking job is only a candidate. Never auto-run.
    candidate=root/OUT/"fresh_candidate"
    write_immutable(candidate,files)
    report={"status":"Q08_REDUCTION_REVIEW_READY_NO_SOLVER","preparation_fingerprint":FP,
            "prepare_report_sha256":REPORT_SHA,"canonical_projection_sha256":CANONICAL_SHA,
            "scalar_checkpoint_sha256":c["scalar_sha256"],"canonical_target_count":len(keys),
            "registered_master_count":len(masters),"direct_registered_master_count":len(keys&masters),
            "nonmaster_demand_count":len(keys-masters),"mandatory_count":len(keys|masters),
            "demand_max_r_s_d":list(maxima),"planned_seed":{"r":9,"s":3,"d":2},
            "historical_projects":reviews,"structural_export_closure_found":coverage,
            "candidate":candidate.relative_to(root).as_posix(),
            "candidate_files":[{"path":p,"sha256":inv.sha(b)} for p,b in sorted(files.items())],
            "solver_executed":False,"exact_reduction_coverage_verified":False,"registry_promoted":False}
    # Snapshot names by report digest; historical directory listing can change.
    dest=root/OUT/("review_"+core.digest(report)+".json")
    payload=(json.dumps(report,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    if dest.exists():
        require(dest.read_bytes()==payload,"review conflict")
    else:
        dest.write_bytes(payload)
    print("Q08_REDUCTION_REVIEW_RESULT",json.dumps({k:v for k,v in report.items() if k!="historical_projects" and k!="candidate_files"}),flush=True)
    print("Q08_REDUCTION_REVIEW_REPORT",json.dumps({"path":str(dest),"sha256":inv.sha(payload)}),flush=True)
    return 0


if __name__=="__main__":
    sys.exit(main())
