"""Read-only historical union/refinement and genuine R/D boundary re-audit.

The old union establishes the master-identification scope, not 530 explicit
coefficient identities. No receipt fabrication or promotion policy change.
"""
import collections
import json
import time
from pathlib import Path
from examples import three_loop_stage5_vp05_global_closure_preaudit as preaudit

STATUS="VP05_GLOBAL_CLOSURE_ANCESTRY_REVIEW_NOT_PROMOTION"
REPORT_SHA="1f2751947bb36a46a18e9f1a05ea03bc749257e6e789e5c344e2e3dcc9cc0f88"
REPORT_NAME="report_1798584326775139900.json"
require=preaudit.require
F=preaudit.F

def refinement_check(parent_candidates,child,row):
    require(bool(child) and child<parent_candidates,"Not a strict-subset refinement")
    require(row.get("refinement_candidate") is True and not row.get("new_masters")
        and not row.get("error") and row["master_count"]==len(child),"Parent refinement row")
    # The serialized missing list must describe the same physical difference.
    return parent_candidates-child

def inverse_exchange(legacy,canonical,rules):
    old=sorted(legacy-canonical);new=sorted(canonical-legacy)
    require(len(old)==len(new)==2 and len(legacy)==len(canonical)==63,"Exchange scope")
    require(all(k in rules and set(rules[k])<=canonical for k in old),"Exchange rule support")
    a,b=(rules[k] for k in old)
    u,v=new
    det=a.get(u,F.zero)*b.get(v,F.zero)-a.get(v,F.zero)*b.get(u,F.zero)
    require(bool(det),"Singular legacy exchange")
    return det

def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_legacy_boundary as legacy_boundary
    from examples import three_loop_stage5_vp05_s_trial as trial
    from examples import three_loop_master_basis_candidate_closure as cc
    from examples import three_loop_master_basis_union_reduction as ur
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    root=link.ROOT.resolve()
    started=time.monotonic()
    w.j.check_host()
    pins={}
    def bind(path,expected=None):
        p=link.scoped(path)
        h=link.sha(p)
        require(expected is None or h==expected,"Hash mismatch "+str(p))
        require(str(p) not in pins or pins[str(p)]==h,"Pin conflict "+str(p))
        pins[str(p)]=h
        return p
    def read(path,expected=None):
        return json.loads(bind(path,expected).read_text(encoding="utf-8"))
    def integral_set(path):
        return link.keys(cc._read_integrals(bind(path),"VP05_full"))
    report=read(root/"vp05_stage5_global_closure_preaudit"/REPORT_NAME,REPORT_SHA)
    require(report["status"]==preaudit.STATUS and report["mandatory_covered"]==78
        and report["union_target_count"]==530 and report["union_covered"]==96
        and len(report["union_unlinked"])==434 and report["formal_s_retention"]==0,"Preaudit scope")
    for p,h in report["evidence"].items():
        q=link.scoped(p)
        require(str(q) not in pins or pins[str(q)]==h,"Inherited pin conflict")
        pins[str(q)]=h
    w.b.r.check_pins(pins)
    m=read(link.MANIFEST,link.MANIFEST_SHA)
    masters=link.keys(m["candidate_masters"])
    unionpath=bind(m["source_union_target_file"])
    union=integral_set(unionpath)
    require(len(masters)==63 and len(union)==530 and link.keys(m["closure_targets"])==masters
        and link.keys([x["target"] for x in report["targets"]])==union,"Manifest scope")
    direct={link.key(x["target"]) for x in report["targets"] if x["rule"] is not None}
    require(len(direct)==96 and union-direct==link.keys(report["union_unlinked"]),"Direct inventory")
    for row in report["targets"]:
        if row["rule"] is not None:
            k=link.key(row["target"]);r=preaudit.exact_decode(row["rule"])
            require(set(r)<=masters and (k not in masters or r=={k:F.one}),"Direct rule scope")
    old=integral_set(m["candidate_master_file"])
    gate=read(root/"vp05_recovery_gate42"/"report_1795820871336224500.json",
        "a6d66cfb273f39ca7643bf4f1f1010c632f84b2c2c986480872bb5ac070c69c0")
    require(gate["review_issues"]==[] and gate["full_closure_proven"] is False
        and link.keys(gate["candidate_comparison"]["legacy_only"])==old-masters
        and link.keys(gate["candidate_comparison"]["manifest_only"])==masters-old,"Exchange receipt scope")
    rules={link.key(k):preaudit.exact_decode(r) for k,r in gate["candidate_rules"]}
    determinant=inverse_exchange(old,masters,rules)
    print("VP05_GLOBAL_ANCESTRY_EXCHANGE",str(F.to_sympy(determinant)),flush=True)
    # Walk every refinement link back to the original union; no latest-file lookup.
    path=Path(m["union_reduction_audit"])
    expected=masters
    chain=[];seen=set()
    issues=[]
    try:
        while True:
            p=bind(path)
            require(p not in seen,"Refinement cycle");seen.add(p)
            u=read(p)
            current=link.keys(u["candidate_masters"])
            require(current==expected and len(current)==u["candidate_master_count"]
                and u["family"]=="VP05_full" and u["solver"]=="masters" and u["baseline_seed"]=="r8s3d0"
                and u["audit_pass"] is True and u["mandatory_target_count"]==530
                and Path(u["source_target_file"]).resolve()==unionpath,"Union/refinement scope")
            copied=integral_set(u["candidate_master_copy"])
            # Only the explicitly certified exchange of the final legacy copy is allowed.
            require(copied==current or (current==masters and copied==old),"Unexpected candidate copy")
            node=dict(path=str(p),envelope=u["required_envelope"],count=len(current),copy_count=len(copied),
                copy_exact_match=copied==current,stage=u.get("stage"))
            if u.get("stage")=="master_basis_candidate_refinement":
                parent=read(u["refined_from_closure_audit"])
                require(parent["family"]=="VP05_full" and parent["baseline_seed"]=="r8s3d0"
                    and parent["solver"]=="masters" and parent["union_target_count"]==530
                    and Path(parent["source_union_target_file"]).resolve()==unionpath,"Refinement parent scope")
                prior=read(parent["union_reduction_audit"])
                parent_candidates=link.keys(prior["candidate_masters"])
                rows=[x for x in parent["boundary_rows"] if x["seed"]==u["refined_from_boundary_seed"]]
                require(len(rows)==1 and u["required_envelope"]==u["refined_from_boundary_seed"],"Refinement seed")
                row=rows[0];missing=refinement_check(parent_candidates,current,row)
                require(link.keys(row["missing_candidate_masters"])==missing,"Refinement missing set")
                source=bind(u["refined_from_master_source"])
                require(Path(row["masters_final"]).resolve()==source and integral_set(source)==current,"Actual refined master source")
                node.update(parent_count=len(parent_candidates),source=str(source),missing=[list(k) for k in sorted(missing)])
                chain.append(node)
                expected=parent_candidates;path=Path(parent["union_reduction_audit"])
            else:
                actual=integral_set(u["masters_final"])
                require(actual==current,"Actual original union master set")
                mandatory=bind(Path(u["project"])/ur.MANDATORY_NAME)
                targets=ur._read_targets(mandatory,"VP05_full")
                require(link.keys(targets)==union and ur._sha256_targets(targets)==u["mandatory_target_sha256"],"Original union mandatory hash")
                node.update(source=str(bind(u["masters_final"])),mandatory=str(mandatory))
                chain.append(node);break
    except (KeyError,OSError,ValueError,RuntimeError) as exc:
        issues.append(str(exc))
    print("VP05_GLOBAL_ANCESTRY_CHAIN",json.dumps(dict(nodes=len(chain),issues=issues)),flush=True)
    # Historical R completion + actual candidate identity; guarded D isolated input equality.
    p=read(link.PREFLIGHT,link.PREFLIGHT_SHA)
    hist=read(legacy_boundary.c.AUDIT_DIR/trial.REPORT,trial.SHA)
    rows={x["seed"]:x for x in hist["rows"]}
    rr=rows["r9s5d2"]
    require(rr["status"]=="HISTORICAL_SET_MATCH_REVIEW" and rr["manifest_match"]
        and integral_set(rr["master_source"])==masters,"R historical actual set")
    d_pins=trial.audit_d(root,p,rows)
    for path,h in d_pins.items():bind(path,h)
    print("VP05_GLOBAL_ANCESTRY_RD",json.dumps(dict(r_historical_set_match=63,d_guarded_isolated_set_match=63)),flush=True)
    # Read-only stopped project inventory to identify reusable artifacts. Do not
    # read a partial master list or treat any equation file as a completion.
    s=root/"kira_vp05_full_stage5_s_trial_r8s6d2"
    require(s.is_dir() and not (s/"standard_guard_running.lock").exists(),"S trial state")
    guard=read(s/"standard_guard_exit.json","29531f453f3e2e6616f71613f9cefd35c113989d32fa1536b6479a0c8d952e4d")
    require(guard.get("success") is False,"Unexpected successful S receipt")
    inv=collections.Counter();sizes=collections.Counter();systems=[]
    for f in s.rglob("*"):
        if f.is_file():
            group=f.relative_to(s).parts[0]
            size=f.stat().st_size;inv[group]+=1;sizes[group]+=size
            if f.name.upper().startswith("SYSTEM"):
                systems.append(dict(path=str(f.relative_to(s)),bytes=size))
    w.b.r.check_pins(pins)
    dest=root/"vp05_stage5_global_closure_ancestry";dest.mkdir(exist_ok=True)
    path=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(path,dict(status=STATUS,union_target_count=530,direct_coefficient_links=96,
        historical_union_refinement_chain_consistent=not issues,chain=chain,chain_issues=issues,
        legacy_exchange_determinant=str(F.to_sympy(determinant)),candidate_count=63,
        r_historical_set_match=True,d_guarded_isolated_set_match=True,
        s_stopped_inventory=dict(files=dict(inv),bytes=dict(sizes),system_files=systems,guard=guard),
        formal_s_retention=0,standard_gates=report["standard_gates"],full_closure_proven=False,
        promotion_ready=False,production_inserted=False,evidence=pins))
    print(STATUS,json.dumps(dict(chain_consistent=not issues,chain_nodes=len(chain),direct_links=96,
        r=63,d=63,s_formal_retention=0,path=str(path),elapsed_s=time.monotonic()-started)),flush=True)

if __name__=="__main__":run()
