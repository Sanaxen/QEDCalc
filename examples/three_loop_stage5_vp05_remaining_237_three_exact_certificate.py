"""Restartable exact sector237 certificates via the common sector109 residual."""
import json
import os
import sys
import time
import subprocess
from pathlib import Path
from functools import lru_cache
from fractions import Fraction
import sympy as sp
from examples.three_loop_stage5_vp05_remaining_206_exact_certificate import (
    TARGET as TARGET206, SHA as RESIDUAL_SHA, exact_certificate, native_axpy, neg,
    components, AFFINE_SHA, INTEGRATED_SHA, TOP_SHA, JOINT_SHA, POINTS, sector,
    geometry, F, decode, encode, project, require, file_hash, sparse, apply_rules,
    mod_value, axpy, det3,
)
from examples.three_loop_stage5_vp05_remaining_coupled_rank import SHA as CERT_SHA

EXT_SHA="bf7151b9997fe538e7d3de1ffb31a96839269e4b401a9a981774da3a4902b65a"
SHA="44b98d3881b3c923536b9ab0f2b4d04bdd4ad5d4e07292e72379c87581a03e85"
AUDIT_SHA="d5ceb4959eaab2c664c5944d8bc04cc80e1e71974411f791bb5cc352fd5abbd0"
from examples.three_loop_stage5_vp05_remaining_237_238_symmetry_quotient import SHA as PREV_SHA,FINAL_SHA,FINAL229_SHA,checked_rules,TARGETS as LAST_TARGETS
from examples.three_loop_stage5_vp05_remaining_last_selected_point_audit import AUDIT_POINTS,STATUS as AUDIT_STATUS,check_receipt
from examples.three_loop_stage5_vp05_remaining_230_final_exact_certificate import verify_external,substitute,TARGETS as FINAL230_TARGETS
from examples.three_loop_stage5_vp05_203_independent_audit import digest
from examples.three_loop_stage5_vp05_remaining_230_exact_certificate import TARGETS as PREVIOUS_TARGETS
from examples.three_loop_stage5_vp05_remaining_external_symmetry import SHA as COUPLED_SHA
STATUS="VP05_237_THREE_EXACT_CERTIFICATES_NOT_RETENTION"
RES=(2,0,1,1,0,1,1,0,0,0,0,0)
FOCUS={RES}
RESIDUALS=(RES,)
SEC=237
TARGETS=LAST_TARGETS[SEC][:3]
GENERIC_POINTS=AUDIT_POINTS[1:]


def certificate_record(a,unit,native,target,rows,refs,regenerate,expected,masters,progress):
    """Generic exact certificate, independently evaluated at the two new points."""
    out,weights,relations=exact_certificate(a,unit,rows,masters,target,progress)
    result_row=decode(native.canonical_row(a,out))
    check={target:(a.one,a.one)}
    native_axpy(a,check,out,(-a.one,a.one))
    for i,c in sorted(weights.items()):
        row=regenerate(refs[i])
        require(row==rows[i],"Independent source regeneration")
        native_axpy(a,check,{j:a.native(v) for j,v in row.items()},neg(c))
    require(not check,"Independent exact combination")
    samples=[]
    for n,pt in enumerate(GENERIC_POINTS):
        try:samples.append({k:v for k,c in result_row.items() if (v:=mod_value(c,pt))}==expected[n])
        except (RuntimeError,ValueError,ZeroDivisionError):samples.append(None)
    return dict(target=target,exact_rule=encode(result_row),candidate_only=set(result_row)<=masters,
        source_replay_verified=True,independent_exact_combination_verified=True,samples=samples,sample_points=GENERIC_POINTS,
        certificate_complete=set(result_row)<=masters and all(samples) and not relations,source_count=len(refs),support=len(weights),
        source_records=[dict(index=i,reference=ref,row=encode(rows[i])) for i,ref in enumerate(refs)],
        weights=native.canonical_row(a,{(i,):c for i,c in weights.items()}),
        candidate_relations=[native.canonical_row(a,r) for r in relations])


def verify_self_symmetry(quotient,ref,vectors,masses,gram):
    """Independently verify the selected positive-power sector109 identity."""
    src=tuple(ref["key"]);image=decode(ref["transformed"])
    require(src in FOCUS and len(image)==1 and next(iter(image.values()))==F.one,"Scalar symmetry scope")
    dst=next(iter(image));require(dst!=src and sector(dst)==sector(src),"Partner sector")
    transform=quotient["transforms"][ref["map_index"]]
    require(transform["sector"]==sector(src),"Transform scope")
    rec=dict(ref,external=transform["external"],mapping=transform["mapping"],
             matched_lines=transform["matched_lines"],projected=encode({dst:F.one}))
    k,img=verify_external(rec,vectors,masses,gram,{dst:{dst:F.one}},{dst})
    row={k:F.one,dst:-F.one}
    require(img=={dst:F.one} and decode(ref["row"])==row,"Exact scalar symmetry")
    return row


def validate_summary(record,target,masters,expected):
    require(tuple(record["target"])==target and record["certificate_complete"] and record["candidate_only"] and
            record["source_replay_verified"] and record["independent_exact_combination_verified"] and len(record["samples"])==2 and all(record["samples"]) and
            tuple(tuple(p) for p in record["sample_points"])==GENERIC_POINTS and
            not record["candidate_relations"] and record["support"]>0,"Certificate scope")
    row=decode(record["exact_rule"]);require(set(row)<=masters,"Exact rule support")
    for n,pt in enumerate(GENERIC_POINTS):
        require({k:v for k,c in row.items() if (v:=mod_value(c,pt))}==expected[n],"Exact rule sample")
    return row


def checkpoint_entries(state,fingerprint,plan):
    require(state["fingerprint"]==fingerprint,"Checkpoint fingerprint")
    entries=state["entries"]
    require([tuple(x["target"]) for x in entries]==list(plan[:len(entries)]),"Checkpoint must be a prefix")
    require(len({x["path"] for x in entries})==len(entries),"Checkpoint duplicate proof")
    return entries


def validate_audit(audit):
    require(audit["status"]==AUDIT_STATUS and audit["sector"]==SEC and audit["input_sha256"]==SHA and audit["historical_witness_replay"] and audit["selected_sources"]==21916,"Point audit scope")
    require(tuple(tuple(s["point"]) for s in audit["points"])==AUDIT_POINTS,"New point order")
    generic=audit["points"][1:]
    require(all(s["rank"]==21916 and not s["candidate_relations"] and not s["singular_source_indices"] and
        {tuple(t["target"]) for t in s["targets"] if t["candidate_only"]}==set(TARGETS) and
        {tuple(t["target"]) for t in s["residuals"] if t["candidate_only"]}==FOCUS for s in generic),"Generic sample scope")
    support=[]
    for point in generic:
        ws=next(x for x in point["residuals"] if tuple(x["target"])==RES)["weights"]
        ids={i for i,c in ws}
        require(len(ids)==len(ws)==945 and all(0<c<point["point"][0] for i,c in ws),"Residual witness scope")
        support.append(ids)
    require(support[0]==support[1],"Identical residual support")
    return generic


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    from examples import three_loop_vp05_residual_identity as identity
    from examples import three_loop_stage5_vp05_203_uv_exact_unit as unit
    from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as arithmetic
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native
    from examples.three_loop_stage5_vp05_remaining_top_batch import read_rules
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host();root=link.ROOT
    ep=root/"vp05_stage5_remaining_external_symmetry"/"report_1798498939747999600.json"
    cp=root/"vp05_stage5_remaining_206_exact_certificate"/"report_1798497390726548000.json"
    jp=root/"vp05_stage5_remaining_joint_block"/"report_1798495216241980000.json"
    tp=root/"vp05_stage5_remaining_top_batch"/"report_1798470530689013400.json"
    qp=root/"vp05_stage5_remaining_237_238_symmetry_quotient"/"report_1798509264615499400.json"
    ap=root/"vp05_stage5_remaining_last_selected_point_audit"/"report_1798510666397296200.json"
    p229=root/"vp05_stage5_remaining_229_final_exact_certificate"/"report_1798505508800965100.json"
    fp=root/"vp05_stage5_remaining_230_final_exact_certificate"/"report_1798501530816680000.json"
    pp=root/"vp05_stage5_remaining_230_exact_certificate"/"report_1798499383555857100.json"
    dp=root/"vp05_stage5_remaining_coupled_rank"/"report_1798498247920222400.json"
    external=link.load_pin(ep,EXT_SHA);cert=link.load_pin(cp,CERT_SHA)
    quotient=link.load_pin(qp,SHA);previous=link.load_pin(pp,PREV_SHA);final230=link.load_pin(fp,FINAL_SHA)
    diagnostic=link.load_pin(dp,COUPLED_SHA)
    audit=link.load_pin(ap,AUDIT_SHA);final229=link.load_pin(p229,FINAL229_SHA)
    check_receipt(quotient,SEC)
    generic=validate_audit(audit)
    require(previous["completed_targets"]==2 and {tuple(x["target"]) for x in previous["results"]}==set(PREVIOUS_TARGETS) and
            all(x["certificate_complete"] and x["source_replay_verified"] and x["independent_exact_combination_verified"] and all(x["samples"]) for x in previous["results"]),"Previous target certificates")
    require(final230["completed_targets"]==3 and {tuple(t["target"]) for t in final230["results"]}==set(FINAL230_TARGETS) and
        all(x["certificate_complete"] and x["independent_exact_combination_verified"] and all(x["samples"]) for x in [final230["residual"],*final230["results"]]),"Final 230 certificate")
    joint=link.load_pin(jp,JOINT_SHA);top=link.load_pin(tp,TOP_SHA)
    require(external["status"]=="VP05_REMAINING_EXTERNAL_SYMMETRY_NOT_RETENTION" and external["both_candidate_only"]==2
        and not external["sample_conflicts"] and not external["singular"] and len(external["rules"])==2 and len(external["maps"])==2,"External report scope")
    require(cert["certificate_complete"] and cert["independent_exact_combination_verified"] and tuple(cert["target"])==TARGET206,"206 evidence")
    pins=dict(quotient["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Pin conflict");pins[p]=h
    for p,h in cert["evidence"].items():pin(p,h)
    for p,h in audit["evidence"].items():pin(p,h)
    for p,h in final229["evidence"].items():pin(p,h)
    for item in final229["proof_artifacts"]:pin(item["path"],item["sha256"])
    pin(ap,AUDIT_SHA);pin(p229,FINAL229_SHA)
    for p,h in ((ep,EXT_SHA),(cp,CERT_SHA),(jp,JOINT_SHA),(tp,TOP_SHA),(qp,SHA),(pp,PREV_SHA),(dp,COUPLED_SHA),(fp,FINAL_SHA)):pin(p,h)
    for item in joint["blocks"]+top["sectors"]+diagnostic["generated_stages"]:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    require(len(masters)==63 and not (set(TARGETS)|FOCUS)&masters,"Master scope")
    affine=link.load_pin(root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    known=read_rules(link,masters,integrated,affine)
    scalar={tuple(k):decode(v) for k,v in cert["verified_residual_rules"]}
    eq={tuple(k):decode(v) for k,v in cert["equivalence_rules"]}
    require(len(scalar)==7 and len(eq)==8 and all(set(v)<=masters for v in scalar.values()),"Prior exact rules")
    comps=components((tuple(k),tuple(j)) for k,j in cert["verified_affine_edges"])
    require(all(len(v)==1 and next(iter(v.values()))==F.one and next(iter(v)) in comps.get(k,()) for k,v in {**scalar,**eq}.items()),"Audited affine edge connectivity")
    additional={**scalar,TARGET206:decode(cert["exact_rule"])}
    require(all(set(v)<=masters for v in additional.values()),"Prior candidate rules")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    mom=[identity.f.a.momentum(x) for x in props];masses=[x.mass for x in props]
    vectors=[tuple(v.coeff(x) for x in identity.old.MOM) for v in mom]
    require(all(sp.expand(v-sum(c*x for c,x in zip(row,identity.old.MOM)))==0 for v,row in zip(mom,vectors)),"Momentum linearity")
    gram=sp.Matrix([[identity.old.dot(i,j) for j in (3,4)] for i in (3,4)])
    new={}
    for rec in external["maps"]:
        k,r=verify_external(rec,vectors,masses,gram,{**known,**additional},masters)
        require(k not in masters and k not in new,"External source scope")
        new[k]=r
    require(new=={tuple(k):decode(v) for k,v in external["rules"]},"Two exact external rules")
    print("VP05_237_EXTERNAL_AUDIT",len(new),flush=True)
    selected=[{tuple(t["target"]) for t in s["targets"] if t["candidate_only"]} for s in external["screens"]]
    require(len(selected)==2 and all(s==set(PREVIOUS_TARGETS) for s in selected),"Previous two targets")
    require(all({tuple(t["target"]) for t in s["targets"] if t["candidate_only"]}==set(TARGETS) for s in quotient["screens"]),"Three quotient targets")
    keys=[tuple(t["target"]) for t in cert["screens"][0]["targets"]]
    require(len(keys)==20 and set(TARGETS)<=set(keys),"Original target order")
    dynamic=geometry(props,jr)
    @lru_cache(maxsize=32768)
    def normal(sec,k):
        if k in known:return known[k]
        if sector(k)==sec:return {k:F.one}
        tag,out=dynamic(k)
        return {k:F.one} if out is None else out
    def raw(k,ij):
        require(ij in kernel,"Derivative scope")
        row=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in row.items() if v!=0}
    added={tuple(x["target"]):decode(x["exact_rule"]) for x in [*previous["results"],final230["residual"],*final230["results"]]}
    extra229=checked_rules(final229,masters,{tuple(x["target"]) for x in external["screens"][0]["targets"] if sector(x["target"])==229})
    require(not set(added)&set(extra229),"Distinct rule scope")
    added.update(extra229)
    del final230,final229
    require(all(set(v)<=masters for v in added.values()),"Previous rules support")
    require(new=={tuple(k):decode(v) for k,v in previous["verified_external_rules"]},"External audit consistency")
    def final(row):return substitute(row,additional,eq,new,added)
    # Rebuild the precise quotient source rows, independently regenerating raw IBP.
    sources=quotient["sources"]
    by_index={r["index"]:r for r in sources}
    require(len(by_index)==len(sources)==21916 and sum(r["kind"]=="self_symmetry" for r in sources)==1,"Selected quotient sources")
    allowed={}
    for item in top["sectors"]+joint["blocks"]:allowed[item["path"]]=(item["sha256"],"saved")
    for item in diagnostic["generated_stages"]:allowed[item["path"]]=(item["sha256"],"new")
    @lru_cache(maxsize=8)
    def source_file(path,sha,mode):
        require(allowed.get(path)==(sha,mode),"Source provenance")
        data=link.load_pin(Path(path),sha)
        field="exact_source_records" if mode=="saved" else "records"
        return {x["index"]:x for x in data[field]}
    @lru_cache(maxsize=32768)
    def dynamic_normal(k):
        if k in known:return known[k]
        tag,out=dynamic(k)
        return {k:F.one} if out is None else out
    def regenerate_res(ref):
        if ref["kind"]=="self_symmetry":
            row=verify_self_symmetry(quotient,ref,vectors,masses,gram)
            return final(project(row,dynamic_normal))
        require(ref["kind"]=="ibp","Source kind")
        mode=ref["projection"]
        rec=source_file(ref["source_path"],ref["source_sha256"],mode)[ref["source_index"]]
        k,ij=tuple(ref["seed"]),tuple(ref["derivative"])
        require(tuple(rec["seed"])==k and tuple(rec["derivative"])==ij and sector(k)&SEC==sector(k),"Source reference")
        original=raw(k,ij);require(original==decode(rec["raw"]),"Raw source regeneration")
        if mode=="saved":
            row=project(original,lambda j:normal(sector(k),j))
            require(row==decode(rec["row"]),"Saved source projection")
            # Quotient search reapplies known candidate rules even to the saved rows.
            row=project(row,lambda j:known.get(j,{j:F.one}))
        else:row=project(original,dynamic_normal)
        return final(row)
    # Checkpoint only complete, independently verified certificates. No partial
    # pivot state is reused. Each proof is a separate immutable artifact.
    dest=root/"vp05_stage5_remaining_237_three_exact_certificate";dest.mkdir(exist_ok=True)
    plan=RESIDUALS+TARGETS
    code_sha=file_hash(__file__)
    fingerprint=digest(dict(code=code_sha,evidence=sorted(pins.items()),plan=plan))
    checkpoint=dest/f"checkpoint_{fingerprint}.json"
    entries=[]
    if checkpoint.exists():
        entries=checkpoint_entries(json.loads(checkpoint.read_text(encoding="utf-8")),fingerprint,plan)
    expected={}
    for n,pt in enumerate(GENERIC_POINTS):
        for r in RESIDUALS:
            witness=next(x for x in generic[n]["residuals"] if tuple(x["target"])==r)
            require(witness["candidate_only"],"Residual modular scope")
            expected.setdefault(r,[]).append(sparse(witness["remainder"],pt[0]))
        for t in generic[n]["targets"]:
            if tuple(t["target"]) not in TARGETS:continue
            require(t["candidate_only"],"Target modular scope")
            expected.setdefault(tuple(t["target"]),[]).append(sparse(t["remainder"],pt[0]))
    proofs={};summaries={}
    for e in entries:
        k=tuple(e["target"]);path=Path(e["path"])
        require(path.resolve().parent==dest.resolve(),"Checkpoint path scope")
        saved=link.load_pin(path,e["sha256"])
        require(saved["status"]==STATUS and saved["fingerprint"]==fingerprint and saved["code_sha256"]==code_sha,"Checkpoint proof provenance")
        proof=saved["certificate"]
        proofs[k]=validate_summary(proof,k,masters,expected[k])
        summaries[k]={x:v for x,v in proof.items() if x not in ("source_records","weights","stage_summaries")}
        del saved,proof
        pin(path,e["sha256"])
        print("VP05_237_FINAL_RESUME",json.dumps(dict(target=k,path=str(path))),flush=True)
    a=arithmetic.install(native.native_preflight())
    def make_progress(target):
        def progress(done,total,pivots):
            if done%25==0 or done==total:
                w.j.check_host();print("VP05_237_FINAL_EXACT_PROGRESS",json.dumps(dict(target=target,done=done,total=total,pivots=pivots)),flush=True)
        return progress
    def summary():
        w.b.r.check_pins(pins);w.j.check_host()
        result=dest/f"report_{time.time_ns()}.json"
        w.j.cov.save_report(result,dict(status=STATUS,residuals=[summaries[k] for k in RESIDUALS if k in summaries],
            results=[summaries[k] for k in TARGETS if k in summaries],proof_artifacts=entries,
            completed_residuals=sum(k in proofs for k in RESIDUALS),completed_targets=sum(k in proofs for k in TARGETS),
            evidence=pins,code_sha256=code_sha,fingerprint=fingerprint,conditional_on_pinned_substitutions=True,
            production_inserted=False,full_closure_proven=False,promotion_ready=False))
        print(STATUS,json.dumps(dict(completed_residuals=sum(k in proofs for k in RESIDUALS),
            completed_targets=sum(k in proofs for k in TARGETS),path=str(result))),flush=True)
    def save(proof,k):
        w.b.r.check_pins(pins);w.j.check_host()
        path=dest/f"proof_{time.time_ns()}.json"
        w.j.cov.save_report(path,dict(status=STATUS,fingerprint=fingerprint,code_sha256=code_sha,certificate=proof,
                                     evidence=pins,conditional_on_pinned_substitutions=True))
        print("VP05_237_FINAL_PROOF",json.dumps(dict(target=k,complete=proof["certificate_complete"],source_count=proof["source_count"],
            support=proof["support"],path=str(path))),flush=True)
        if not proof["certificate_complete"]:return False
        proofs[k]=validate_summary(proof,k,masters,expected[k])
        summaries[k]={x:v for x,v in proof.items() if x not in ("source_records","weights","stage_summaries")}
        h=file_hash(path);entries.append(dict(target=k,path=str(path),sha256=h))
        tmp=checkpoint.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(fingerprint=fingerprint,entries=entries),indent=2),encoding="utf-8")
        os.replace(tmp,checkpoint)
        pin(path,h);summary()
        return True
    # Common residual has identical 945-source support at both generic points.
    for residual,count in zip(RESIDUALS,(945,)):
        if residual in proofs:continue
        ws=[next(x for x in point["residuals"] if tuple(x["target"])==residual) for point in generic]
        used=set().union(*(set(i for i,c in x["weights"]) for x in ws))
        require(len(used)==count and used<=set(by_index),"Residual support")
        refs=[by_index[i] for i in sorted(used)];rows=[]
        for i,ref in enumerate(refs,1):
            rows.append(regenerate_res(ref))
            if i%200==0:w.j.check_host();print("VP05_237_FINAL_REGENERATE",i,len(refs),flush=True)
        for n,pt in enumerate(GENERIC_POINTS):
            by_weight=dict(ws[n]["weights"])
            require(len(by_weight)==len(ws[n]["weights"])==count and set(by_weight)==used,"Residual sample support")
            check={residual:1}
            for ref,row in zip(refs,rows):
                c=by_weight[ref["index"]];require(0<c<pt[0],"Residual witness coefficient")
                axpy(check,{k:v for k,b in row.items() if (v:=mod_value(b,pt))},-c,pt[0])
            require(check==expected[residual][n] and set(check)<=masters,"Residual modular witness replay")
        rec=certificate_record(a,unit,native,residual,rows,refs,regenerate_res,expected[residual],masters,make_progress(residual))
        if not save(rec,residual):return
        del rows,refs,rec
    source_file.cache_clear()
    residual_rule={k:proofs[k] for k in RESIDUALS}
    def final_target(row):return substitute(final(row),residual_rule)
    for target in TARGETS:
        if target in proofs:continue
        current=[{target:1} for _ in POINTS];records={};stages=[]
        def stage(item,topstage=False):
            data=link.load_pin(Path(item["path"]),item["sha256"]);sec=item["sector"]
            if topstage:forms=[next(f for f in s["targets"] if tuple(f["target"])==target) for s in data["screens"]]
            else:forms=[next(f for f in data["forms"] if f["point"]==n and f["target"]==keys.index(target)) for n in range(2)]
            use={idx for f in forms for idx,c in f["weights"]}
            indexed={x["index"]:x for x in data["exact_source_records"]}
            require(use<=set(indexed),"Witness indices")
            rows={}
            for idx in sorted(use):
                rec=indexed[idx];k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
                require(sector(k)==sec,"Source sector")
                original=raw(k,ij);require(original==decode(rec["raw"]),"Original IBP regeneration")
                row=project(original,lambda j:normal(sec,j))
                require(row==decode(rec["row"]),"Source projection")
                rows[idx]=row
                ref=(k,ij);rr=final_target(row)
                if ref in records:require(records[ref]==rr,"Duplicate source disagreement")
                else:records[ref]=rr
            for n,f in enumerate(forms):
                pt=POINTS[n];out=dict(current[n])
                for idx,c in f["weights"]:
                    require(0<c<pt[0],"Witness coefficient")
                    axpy(out,{k:v for k,b in rows[idx].items() if (v:=mod_value(b,pt))},-c,pt[0])
                require(out==sparse(f["remainder"],pt[0]),"Stage witness replay")
                current[n]=out
            if use:stages.append(dict(sector=sec,topstage=topstage,sources=len(use),path=item["path"],sha256=item["sha256"]))
            w.j.check_host()
        stage(next(x for x in top["sectors"] if x["sector"]==SEC),True)
        for item in joint["blocks"]:stage(item)
        prior=[[row] for row in current]
        for r in (additional,eq,new,added,residual_rule):
            prior,singular=apply_rules(prior,[target],masters,r);require(not any(x["point"]==1 for x in singular),"Second historical point substitution regularity")
        old=next(x for x in quotient["screens"][1]["targets"] if tuple(x["target"])==target)
        require(prior[1][0]==sparse(old["remainder"],POINTS[1][0]) and set(prior[1][0])<=masters,"Historical second point replay")
        refs=sorted(records,key=lambda ref:(sector(ref[0]).bit_count(),sector(ref[0]),ref));rows=[records[ref] for ref in refs]
        def regen_target(ref):
            k,ij=ref
            return final_target(project(raw(k,ij),lambda j:normal(sector(k),j)))
        rec=certificate_record(a,unit,native,target,rows,refs,regen_target,expected[target],masters,make_progress(target))
        rec["stage_summaries"]=stages
        if not save(rec,target):return
        del rec,rows,refs
    summary()


if __name__=="__main__":run()
