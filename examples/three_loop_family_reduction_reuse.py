"""Family-level saved FORM audit/merge and gap-only Kira candidate staging.

Only registered-coordinate graphs with authoritative config and master-list
identity are admitted. No database reads, no solver launch, no overwriting
historical output. Conflicting exact rules reject the whole source export.
"""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path

from examples import three_loop_coefficient_inventory as inv
from examples import three_loop_q08_reduction_review as legacy
from three_loop import exact_master_coefficient_api as core

require=inv.require
TARGET="exact_family_missing_plus_registered_targets.txt"
OUT=Path("output/three_loop_family_coefficient_reduction")
# Q02 historical envelope; Q10 raw propagator powers have r=9,d=2,
# and the historical Q10 numerator boundary used s=4. Actual demand may
# increase any component. These are initial gap seeds, not closure proofs.
# Q07 historical full-master envelope r8s4d2; physical seed r=9.
# Q22 historical full-master envelope r8s3d2; physical seed r=9.
# Six added families: historical registered candidate r8s3d{1,2,3},
# lifted to physical seed r=9. Demand/anchors can expand the envelope.
FLOORS={"Q02_full":(9,4,2),"Q10_full":(9,4,2),"Q07_full":(9,4,2),"Q22_full":(9,3,2),
        "Q05_full":(9,3,3),"Q09_full":(9,3,2),"Q18_full":(9,3,1),
        "Q20_full":(9,3,1),"Q17_full":(9,3,2),"Q12_full":(9,3,2)}


def config_bytes(family,definition):
    lines=["integralfamilies:",f'  - name: "{family}"',"    loop_momenta: [k, l, r]",
           f'    top_level_sectors: [{definition["top_sector"]}]',"    propagators:"]
    for p in definition["propagators"]:
        mass="0" if p["mass"]=="0" else json.dumps(p["mass"])
        lines.append(f'      - [{json.dumps(p["momentum"])}, {mass}]')
    data=("\n".join(lines)+"\n").encode("utf-8")
    require(inv.sha(data)==definition["source_config_sha256"],"registered config generation mismatch")
    return data


def normalize_rules(masters,rules,zeros,field):
    require(not set(rules)&set(zeros) and not masters&set(zeros),"contradictory FORM graph")
    out={}
    for k,terms in rules.items():
        acc=defaultdict(list)
        for expr,child in terms:acc[child].append(field.exact(expr))
        row={child:field.pairwise_sum(vals) for child,vals in acc.items()}
        row={child:v for child,v in row.items() if v}
        if k in masters:
            require(row=={k:field.exact(1)},"nonidentity master rule")
            continue
        require(bool(row),"implicit zero rule requires review")
        out[k]=tuple((v.as_expr(),child) for child,v in sorted(row.items()))
    return out,set(zeros)


def merge_graph(rules,zeros,new_rules,new_zeros,field):
    """Transactional union: overlapping exact rows must agree coefficient by coefficient."""
    require(not (set(rules)&new_zeros or zeros&set(new_rules)),"zero/nonzero export conflict")
    for k in set(rules)&set(new_rules):
        a,b=rules[k],new_rules[k]
        require(len(a)==len(b) and all(x[1]==y[1] and field.exact(x[0])==field.exact(y[0]) for x,y in zip(a,b)),
                "different overlapping FORM reduction rows")
    return {**rules,**new_rules},zeros|new_zeros


def closure(masters,rules,zeros,targets):
    memo={};active=set();missing=set()
    def visit(k):
        if k in masters or k in zeros:return True
        if k in memo:return memo[k]
        require(k not in active,"cycle in combined FORM graph")
        if k not in rules:
            missing.add(k);memo[k]=False;return False
        active.add(k)
        outcomes=[visit(c) for _,c in rules[k]]
        active.remove(k);memo[k]=all(outcomes);return memo[k]
    unresolved=[k for k in sorted(targets) if not visit(k)]
    return {"target_count":len(targets),"resolved_target_count":len(targets)-len(unresolved),
            "unresolved_targets":[list(k) for k in unresolved],"missing_dependencies":[list(k) for k in sorted(missing)],
            "closure":not unresolved,"master_count":len(masters),"rule_count":len(rules),"zero_rule_count":len(zeros)}


def reachable_graph(masters,rules,zeros,targets):
    require(closure(masters,rules,zeros,targets)["closure"],"unclosed required graph")
    rr={};zz=set()
    def visit(k):
        if k in masters or k in rr or k in zz:return
        if k in zeros:zz.add(k);return
        rr[k]=rules[k]
        for _,c in rr[k]:visit(c)
    for k in targets:visit(k)
    return rr,zz


def load_export(root,family,definition,kinematics,masters,field,project,form):
    from three_loop.master_coefficient_api import load_reduction_graph
    cfg=project/"config/integralfamilies.yaml";kin=project/"config/kinematics.yaml";result=form.parent
    require(form.is_file() and not form.is_symlink() and form.stat().st_size<=inv.MAX_READ,"invalid FORM file")
    require(legacy.normalized_yaml_bytes(inv.read_bytes(cfg))==config_bytes(family,definition)
            and legacy.normalized_yaml_bytes(inv.read_bytes(kin))==kinematics.encode("utf-8"),"config/kinematics mismatch")
    lists={}
    for name in ("masters","masters.final","master"):
        p=result/name
        if p.is_file() and not p.is_symlink():lists[p]=inv.key_file(p,family,allow_kira_comment=True)
    # masters.final can be a subset for selected targets. All lists must be
    # subsets of the registered full basis; one authoritative list must equal it.
    require(bool(lists) and all(v<=masters for v in lists.values()),"master list contains unregistered keys")
    full=next((p for p,v in lists.items() if v==masters),None)
    require(full is not None,"no full registered master list")
    files=[cfg,kin,form,*lists]
    pinned={p.relative_to(root).as_posix():inv.pinned_record(root,p) for p in files}
    require(all(v.get("sha256") for v in pinned.values()),"source hash unavailable")
    m,r,z=load_reduction_graph(form,full,family)
    require(m==masters,"parsed full master list mismatch")
    r,z=normalize_rules(m,r,z,field)
    require(bool(r or z),"empty or identity-only export")
    require(all(inv.sha(inv.read_bytes(root/p))==v["sha256"] for p,v in pinned.items()),"source changed during FORM parse")
    return r,z,pinned


def gap_files(family,definition,kinematics,masters,missing):
    require(bool(missing),"no missing targets")
    mandatory=masters|missing
    maxima=tuple(max(legacy.metrics(k)[i] for k in mandatory) for i in range(3))
    floor=FLOORS[family];r,s,d=(max(a,b) for a,b in zip(maxima,floor))
    top=definition["top_sector"]
    require(all(all(x<=0 for x in k[definition["physical_count"]:]) for k in mandatory),"positive auxiliary index requires review")
    job=f"""jobs:
  - reduce_sectors:
      reduce:
        - {{topologies: [{family}], sectors: [{top}], r: {r}, s: {s}, d: {d}}}
      select_integrals:
        select_mandatory_list:
          - [{family},{TARGET}]
      run_symmetries: true
      run_initiate: true
      run_triangular: false
      run_back_substitution: false
      run_firefly: true
  - kira2form:
      target:
        - [{family},{TARGET}]
"""
    files={"config/integralfamilies.yaml":config_bytes(family,definition),
           "config/kinematics.yaml":kinematics.encode("utf-8"),"jobs.yaml":job.encode("utf-8"),
           TARGET:("".join(family+"["+",".join(map(str,k))+"]\n" for k in sorted(mandatory))).encode("ascii")}
    return files,{"r":r,"s":s,"d":d}


def review_family(root,family,diagrams,field):
    _,_,defs,cat,_=inv.load_scope(root)
    definition=defs["families"][family];kinematics=defs["kinematics_yaml"]
    keys=tuple(inv.parse_key(x,family) for x in next(c for c in cat["families"] if c["family"]==family)["masters"])
    masters=set(keys);targets=set().union(*(set(v) for v in diagrams.values()))
    rules={};zeros=set();sources={};reviews=[]
    projects=inv.discover_projects(root,[family])[family]
    # Completed isolated gap runs are outside output/kira_* discovery. They
    # become reuse candidates only with a successful guarded solver receipt.
    for project in sorted((root/OUT/family).glob("*/fresh_candidate")):
        receipt=project/"exact_kira_exit.json";result=project/"results"/family
        if not receipt.is_file() or not result.is_dir():continue
        guard=inv.read_json(receipt)
        if guard.get("success") is True and guard.get("reason")=="kira_exit" and guard.get("kira_returncode")==0:
            projects.append({"project":project.relative_to(root).as_posix(),"result_dir":result.relative_to(root).as_posix(),
                             "form_export_present":True,"guard_receipt":receipt.relative_to(root).as_posix()})
    for p in projects:
        if not p["form_export_present"]:continue
        project=root/p["project"];result=root/p["result_dir"]
        for form in sorted(result.glob("*.inc")):
            row={"form":form.relative_to(root).as_posix()}
            try:
                rr,zz,files=load_export(root,family,definition,kinematics,masters,field,project,form)
                if "guard_receipt" in p:
                    rc=root/p["guard_receipt"];files[p["guard_receipt"]]=inv.pinned_record(root,rc)
                merged,z=merge_graph(rules,zeros,rr,zz,field)
                coverage_now=closure(masters,merged,z,targets)
                # Only merge an acyclic graph; include disconnected rows in
                # cycle validation rather than silently guessing missing keys.
                closure(masters,merged,z,set(merged))
                rules,zeros=merged,z;sources.update(files)
                row.update(status="ACCEPTED",rule_count=len(rr),zero_rule_count=len(zz),
                           target_resolved_after_merge=coverage_now["resolved_target_count"])
            except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
                row.update(status="REJECTED",detail=str(exc))
            reviews.append(row)
    coverage=closure(masters,rules,zeros,targets)
    individual={g:closure(masters,rules,zeros,v) for g,v in diagrams.items()}
    report={"status":"SAVED_FORM_CLOSURE_PASS" if coverage["closure"] else "SAVED_FORM_CLOSURE_GAPS",
            "family":family,"diagrams":sorted(diagrams),"coverage":coverage,"individual_coverage":individual,
            "source_files":sources,"exports":reviews,"solver_executed":False,"registry_promoted":False}
    if not coverage["closure"]:
        missing={tuple(k) for k in coverage["missing_dependencies"]}
        files,seed=gap_files(family,definition,kinematics,masters,missing)
        identity=core.digest({"family":family,"files":{p:inv.sha(b) for p,b in sorted(files.items())}})
        candidate=root/OUT/family/identity/"fresh_candidate"
        legacy.write_immutable(candidate,files)
        report.update(gap_candidate=candidate.relative_to(root).as_posix(),gap_seed=seed,
                      gap_mandatory_count=len(missing|masters),
                      gap_files=[{"path":p,"sha256":inv.sha(b)} for p,b in sorted(files.items())])
    dest=root/OUT/family/("review_"+core.digest(report)+".json")
    dest.parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(report,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf-8")
    if dest.exists():require(dest.read_bytes()==data,"family review conflict")
    else:core.atomic_json(dest,report)
    print("FAMILY_REUSE_REVIEW",json.dumps({"path":str(dest),**report}),flush=True)
    return report,keys,rules,zeros
