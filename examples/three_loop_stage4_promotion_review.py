"""Stage-4 read-only promotion review and storage inventory.
No solver execution, registry edit, deletion or modification of calculation artifacts.
This is an evidence consistency review, not an independent IBP proof.
"""
from __future__ import annotations
import hashlib,json,os,shutil,stat,subprocess
from pathlib import Path
from collections import Counter
from examples import three_loop_master_basis_batch_controller as c
from examples import three_loop_master_basis_candidate_closure as cc
from examples import three_loop_master_basis_boundary_audit as ba
from three_loop import master_basis_api as api

def require(ok,message):
    if not ok:raise ValueError(message)

def scoped(path,root):
    p=Path(path).resolve(strict=True)
    require(p.is_relative_to(root.resolve()),"Path outside expected scope: "+str(p))
    return p

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def load(path):
    d=json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(d,dict),"Expected object: "+str(path))
    return d

def verify_ready(family,ready):
    from three_loop import master_basis_correction_policy as correction
    if family in correction.CORRECTIONS:
        return correction.verify_family(c.ROOT,family,ready)
    audit_root=c.AUDIT_DIR.resolve()
    output=(c.ROOT/"output").resolve()
    r=load(ready)
    require(r.get("family")==family and r.get("stage")=="master_basis_promotion_ready" and r.get("audit_pass") is True,"Invalid ready identity")
    from three_loop import vp05_registration_policy as vp05
    if r.get("proof_mode")==vp05.MODE:
        require(family==vp05.FAMILY,"Alternative proof mode restricted to VP05")
        return vp05.verify_ready(c.ROOT,ready,r)
    if family=="VP03_full":
        from three_loop import vp03_operational_review_policy as vp03
        return vp03.verify_ready(c.ROOT,ready,r)
    spec=api.build_family_spec(family)
    baseline=spec.baseline_seed
    require(r.get("baseline_seed")==baseline.tag,"Baseline mismatch")
    n=r["master_count"]
    require(type(n) is int and n>0 and r["proposed_master_basis_id"]==family.removesuffix("_full")+f"_final{n}","Invalid basis ID/count")
    source=scoped(r["master_basis_source"],output)
    masters=set(cc._read_integrals(source,family))
    require(len(masters)==n,"Master source count mismatch")
    proof=scoped(r["proof_audit"],audit_root);a=load(proof)
    require(a.get("family")==family and a.get("baseline_seed")==baseline.tag and a.get("audit_pass") is True and a.get("stable_under_one_axis_extensions") is True and not a.get("errors"),"Proof not stable/passing")
    evidence=[ready,source,proof]
    mode=r["proof_mode"]
    if mode=="masters-initiate-union-plus-iterative-one-axis-closure":
        require(a.get("solver")=="masters" and a.get("candidate_master_count")==n,"Closure identity/count mismatch")
        envelope=cc._parse_seed(a["candidate_envelope"])
        require(proof== (audit_root/(cc._stem(family,"masters",baseline,envelope)+"_audit.json")).resolve(),"Wrong closure path")
        manifest=scoped(proof.with_name(proof.name.replace("_audit.json","_manifest.json")),audit_root);m=load(manifest)
        for key in ("family","baseline_seed","solver","candidate_envelope","candidate_master_file","candidate_master_count","closure_mode","closure_target_count","union_reduction_audit","source_union_target_file","union_target_count"):
            require(m.get(key)==a.get(key),"Manifest mismatch: "+key)
        require(scoped(a["candidate_master_file"],output)==source and set(m["candidate_masters"])==masters,"Candidate mismatch")
        targets=m["closure_targets"]
        require(len(targets)==len(set(targets))==a["closure_target_count"] and masters<=set(targets),"Closure target mismatch")
        union=scoped(a["union_reduction_audit"],audit_root);u=load(union)
        require(u.get("family")==family and u.get("baseline_seed")==baseline.tag and u.get("solver")=="masters" and u.get("audit_pass") is True and u.get("candidate_master_count")==n and u.get("required_envelope")==envelope.tag,"Union/refinement identity mismatch")
        require(set(u["candidate_masters"])==masters and scoped(u["candidate_master_copy"],output)==source,"Union/refinement candidate mismatch")
        union_source=scoped(a["source_union_target_file"],output)
        require(scoped(u["source_target_file"],output)==union_source,"Union source mismatch")
        union_targets=set(cc._read_integrals(union_source,family))
        require(len(union_targets)==a["union_target_count"]==u["mandatory_target_count"],"Union count mismatch")
        if a["closure_mode"]=="union-plus-candidate":
            require(set(targets)==union_targets|masters,"Closure union scope mismatch")
        elif a["closure_mode"]=="refined-candidate-only":
            require(set(targets)==masters and u.get("stage")=="master_basis_candidate_refinement","Refined scope mismatch")
            # A refinement link must exist; earlier audit may have historical
            # project paths. Do not silently treat its presence as exact replay.
            prev=scoped(u["refined_from_closure_audit"],audit_root)
            p=load(prev)
            require(p.get("family")==family and p.get("baseline_seed")==baseline.tag,"Refinement parent identity mismatch")
            match=[x for x in p.get("boundary_rows",[]) if x.get("seed")==u.get("refined_from_boundary_seed")]
            require(len(match)==1 and match[0].get("refinement_candidate") is True and not match[0].get("new_masters") and match[0].get("master_count")==n,"Refinement parent row mismatch")
            evidence.append(prev)
        else:raise ValueError("Unsupported closure mode")
        evidence.extend([manifest,union,union_source])
        rows=a["boundary_rows"];seeds=envelope.one_axis_extensions()
        require(len(rows)==3 and {x["seed"] for x in rows}=={x.tag for x in seeds},"Boundary scope mismatch")
        for seed in seeds:
            row=next(x for x in rows if x["seed"]==seed.tag)
            project=scoped(row["project"],output)
            require(project==cc._project(family,"masters",baseline,seed).resolve(),"Boundary project mismatch")
            require(row.get("stable") is True and not row.get("error") and not row.get("missing_candidate_masters") and not row.get("new_masters") and row.get("master_count")==n,"Boundary not stable")
            receipt=project/"standard_guard_exit.json";g=load(receipt)
            require(g.get("success") is True and g.get("reason")=="kira_exit" and g.get("kira_returncode")==0,"Boundary completion not verified")
            mandatory=project/cc.MANDATORY_NAME
            require(cc._read_integrals(mandatory,family)==targets,"Boundary input mismatch")
            master_path,actual,actual_mode=api.find_or_infer_masters(project,family,mandatory_targets=targets)
            require(set(actual)==masters and Path(row["masters_final"]).resolve()==master_path.resolve(),"Actual boundary masters mismatch")
            evidence.extend([receipt,mandatory,master_path])
    elif mode=="stable-one-axis-baseline":
        require(a.get("union_reduction_needed") is False and a.get("baseline_master_count")==n and scoped(a["baseline_master_source"],output)==source,"Baseline proof mismatch")
        solver=a["boundary_solver"];rows=a["boundary_rows"];seeds=baseline.one_axis_extensions()
        require(len(rows)==3 and {x["seed"] for x in rows}=={x.tag for x in seeds},"Boundary scope mismatch")
        for seed in seeds:
            row=next(x for x in rows if x["seed"]==seed.tag)
            path=scoped(ba._generic_master_copy(family,solver,seed),output)
            actual=set(cc._read_integrals(path,family))
            require(row.get("stable") is True and masters<=actual and len(actual)==row.get("master_count"),"Baseline retention mismatch")
            # Retention is the historical criterion; any extra masters need
            # review rather than automatic promotion by this stricter audit.
            require(actual==masters,"Additional boundary masters require review")
            evidence.append(path)
    else:raise ValueError("Proof mode requires manual review: "+mode)
    return {"basis_id":r["proposed_master_basis_id"],"master_count":n,"proof_mode":mode,
            "evidence":[{"path":str(p),"sha256":digest(p)} for p in dict.fromkeys(evidence)]}

def disk_inventory(root):
    def linked(st):
        return stat.S_ISLNK(st.st_mode) or bool(getattr(st,"st_file_attributes",0)&0x400)
    def scan(path):
        size=files=skipped=0;errors=[]
        stack=[path]
        while stack:
            p=stack.pop()
            try:
                st=p.lstat()
                if linked(st):skipped+=1;continue
                if stat.S_ISDIR(st.st_mode):
                    with os.scandir(p) as entries:stack.extend(Path(e.path) for e in entries)
                elif stat.S_ISREG(st.st_mode):size+=st.st_size;files+=1
            except OSError as e:
                if len(errors)<10:errors.append(str(e))
        return {"path":str(path),"logical_bytes":size,"files":files,"skipped_links":skipped,"errors":errors}
    rows=[scan(p) for p in root.iterdir()]
    return {"free_bytes":shutil.disk_usage(root).free,"logical_bytes_not_allocated":True,
            "entries":sorted(rows,key=lambda r:r["logical_bytes"],reverse=True)}

def main():
    from three_loop import master_basis_correction_policy as correction
    with c._controller_lock():
        p=subprocess.run(["wsl.exe","--exec","pgrep","-x","kira"],capture_output=True,text=True,timeout=30)
        require(p.returncode==1 and not p.stdout.strip() and not p.stderr.strip(),"Kira process check not clear")
        c._cache_registry_once()
        _,registry_audit=api._global_registry()
        registry=registry_audit["canonical_registry"]
        deferred=c._load_deferred()["active"]
        rows=[]
        for family,entry in registry.items():
            registered=entry.get("master_basis_id")
            ready=c._promotion_ready_path(family)
            row={"family":family,"registered_basis_id":registered}
            if family in deferred:
                row.update(status="DEFERRED_REVIEW" if registered or ready.exists() else "DEFERRED",reason=deferred[family]["reason"])
            elif ready.exists() or family in correction.CORRECTIONS:
                try:
                    row.update(verify_ready(family,ready))
                    require(not registered or registered==row["basis_id"],"Registry conflicts with ready evidence")
                    row["status"]="REGISTERED_MATCH" if registered else "READY_EVIDENCE_MATCH"
                except Exception as exc:row.update(status="REVIEW_REQUIRED",reason=str(exc))
            elif registered:row["status"]="LEGACY_REGISTERED_NOT_REAUDITED"
            else:row["status"]="MISSING_READY"
            rows.append(row)
            print("STAGE4_FAMILY",json.dumps({k:v for k,v in row.items() if k!="evidence"},ensure_ascii=False),flush=True)
        unknown=sorted(set(deferred)-set(registry))
        summary=Counter(row["status"] for row in rows)
        print("STAGE4_COUNTS",json.dumps({"families":len(rows),"counts":dict(summary),"unknown_deferred":unknown}),flush=True)
        inventory=disk_inventory(c.ROOT/"output")
        for row in inventory["entries"][:30]:print("STAGE4_STORAGE",json.dumps(row,ensure_ascii=False),flush=True)
        print("STAGE4_FREE_BYTES",inventory["free_bytes"],flush=True)
        report=c.AUDIT_DIR/"three_loop_stage4_promotion_review.json"
        # New report only, not overwrite existing evidence.
        with report.open("x",encoding="utf-8") as f:
            json.dump({"schema_version":1,"status":"READ_ONLY_REVIEW_NOT_PROMOTION","families":rows,
                "counts":dict(summary),"unknown_deferred":unknown,"storage":inventory},f,indent=2,ensure_ascii=False)
        print("STAGE4_REPORT",str(report),flush=True)
        return 0 if not unknown and not any(r["status"] in ("REVIEW_REQUIRED","MISSING_READY","DEFERRED_REVIEW") for r in rows) else 2

if __name__=="__main__":raise SystemExit(main())
