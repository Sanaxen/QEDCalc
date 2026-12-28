"""Independent exact residual and three sector230 target certificates after symmetry quotient."""
import json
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
SHA="3220866a1370447482b706b5bd3d4111296445b7120f152d606a09d64c7e7dd3"
from examples.three_loop_stage5_vp05_remaining_230_symmetry_quotient import RES,PARTNER,SHA as PREV_SHA
from examples.three_loop_stage5_vp05_remaining_230_exact_certificate import TARGETS as PREVIOUS_TARGETS
from examples.three_loop_stage5_vp05_remaining_external_symmetry import SHA as COUPLED_SHA
STATUS="VP05_230_FINAL_EXACT_CERTIFICATES_NOT_RETENTION"
TARGETS=((0,1,1,0,0,2,1,1,0,0,-2,0),(0,1,1,0,0,2,1,1,0,0,-1,-1),(0,1,1,0,0,2,1,1,0,0,0,-2))


def verify_external(rec,vectors,masses,gram,known,masters):
    """Independent positive-line identity check using a 5x5 substitution matrix."""
    src=tuple(rec["key"]);image=decode(rec["transformed"])
    require(len(src)==12 and len(image)==1 and next(iter(image.values()))==F.one,"Scalar image")
    dst=next(iter(image))
    require(len(dst)==12 and all(v>=0 for v in src+dst),"Positive powers")
    E=sp.Matrix(rec["external"]);L=sp.Matrix([[sp.Rational(x) for x in r] for r in rec["mapping"]])
    require(E.shape==(2,2) and L.shape==(3,5) and abs(E.det())==1 and abs(L[:,:3].det())==1,"Jacobians")
    require(all(sp.expand(x)==0 for x in E*gram*E.T-gram),"Gram invariant")
    T=L.col_join(sp.zeros(2,3).row_join(E))
    matched=rec["matched_lines"]
    require(sorted(i for i,j,s in matched)==[i for i,v in enumerate(src) if v] and
            sorted(j for i,j,s in matched)==[j for j,v in enumerate(dst) if v],"Positive line bijection")
    for i,j,s in matched:
        require(s in (-1,1) and src[i]==dst[j] and masses[i]==masses[j],"Power/mass")
        require(sp.Matrix([vectors[i]])*T==s*sp.Matrix([vectors[j]]),"Momentum identity")
    require(dst in known and set(known[dst])<=masters,"Destination exact evidence")
    require(known[dst]==decode(rec["projected"]),"Destination rule replay")
    return src,known[dst]


def substitute(row,*rules):
    for r in rules:row=project(row,lambda k:r.get(k,{k:F.one}))
    return row


def verify_self_symmetry(quotient,ref,vectors,masses,gram):
    """Verify the only used symmetry row without trusting the search engine."""
    require(tuple(ref["key"])==RES and decode(ref["transformed"])=={PARTNER:F.one},"Symmetry witness scope")
    # Reuse the independent matrix/power verifier with the partner as an identity,
    # not as a candidate master in any calculation.
    rec=dict(ref,external=quotient["external"],mapping=quotient["mapping"],
             matched_lines=quotient["matched_lines"],projected=encode({PARTNER:F.one}))
    k,img=verify_external(rec,vectors,masses,gram,{PARTNER:{PARTNER:F.one}},{PARTNER})
    row={k:F.one,PARTNER:-F.one}
    require(img=={PARTNER:F.one} and decode(ref["row"])==row,"Symmetry relation")
    return row


def certificate_record(a,unit,native,target,rows,refs,regenerate,expected,masters,progress):
    """Exact elimination and independent weighted source regeneration."""
    out,weights,relations=exact_certificate(a,unit,rows,masters,target,progress)
    result_row=decode(native.canonical_row(a,out))
    check={target:(a.one,a.one)}
    native_axpy(a,check,out,(-a.one,a.one))
    for i,c in sorted(weights.items()):
        row=regenerate(refs[i])
        require(row==rows[i],"Independent source regeneration")
        native_axpy(a,check,{j:a.native(v) for j,v in row.items()},neg(c))
    require(not check,"Independent exact combination")
    sample=[]
    for n,pt in enumerate(POINTS):
        try:sample.append({k:v for k,c in result_row.items() if (v:=mod_value(c,pt))}==expected[n])
        except (RuntimeError,ValueError,ZeroDivisionError):sample.append(None)
    complete=set(result_row)<=masters and all(sample) and not relations
    return dict(target=target,exact_rule=encode(result_row),candidate_only=set(result_row)<=masters,
        source_replay_verified=True,independent_exact_combination_verified=True,samples=sample,
        certificate_complete=complete,source_count=len(refs),support=len(weights),
        source_records=[dict(index=i,reference=ref,row=encode(rows[i])) for i,ref in enumerate(refs)],
        weights=native.canonical_row(a,{(i,):c for i,c in weights.items()}),
        candidate_relations=[native.canonical_row(a,r) for r in relations])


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
    qp=root/"vp05_stage5_remaining_230_symmetry_quotient"/"report_1798499935564635200.json"
    pp=root/"vp05_stage5_remaining_230_exact_certificate"/"report_1798499383555857100.json"
    dp=root/"vp05_stage5_remaining_coupled_rank"/"report_1798498247920222400.json"
    external=link.load_pin(ep,EXT_SHA);cert=link.load_pin(cp,CERT_SHA)
    quotient=link.load_pin(qp,SHA);previous=link.load_pin(pp,PREV_SHA)
    diagnostic=link.load_pin(dp,COUPLED_SHA)
    require(quotient["both_residual_candidate_only"] and tuple(quotient["residual"])==RES and tuple(quotient["partner"])==PARTNER and
            quotient["candidate_relations"]==[0,0] and quotient["singular_source_indices"]==[[],[]],"Quotient scope")
    require(previous["completed_targets"]==2 and {tuple(x["target"]) for x in previous["results"]}==set(PREVIOUS_TARGETS) and
            all(x["certificate_complete"] and x["source_replay_verified"] and x["independent_exact_combination_verified"] and all(x["samples"]) for x in previous["results"]),"Previous target certificates")
    joint=link.load_pin(jp,JOINT_SHA);top=link.load_pin(tp,TOP_SHA)
    require(external["status"]=="VP05_REMAINING_EXTERNAL_SYMMETRY_NOT_RETENTION" and external["both_candidate_only"]==2
        and not external["sample_conflicts"] and not external["singular"] and len(external["rules"])==2 and len(external["maps"])==2,"External report scope")
    require(cert["certificate_complete"] and cert["independent_exact_combination_verified"] and tuple(cert["target"])==TARGET206,"206 evidence")
    pins=dict(quotient["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Pin conflict");pins[p]=h
    for p,h in cert["evidence"].items():pin(p,h)
    for p,h in ((ep,EXT_SHA),(cp,CERT_SHA),(jp,JOINT_SHA),(tp,TOP_SHA),(qp,SHA),(pp,PREV_SHA),(dp,COUPLED_SHA)):pin(p,h)
    for item in joint["blocks"]+top["sectors"]+diagnostic["generated_stages"]:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    require(len(masters)==63 and not (set(TARGETS)|{RES,PARTNER})&masters,"Master scope")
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
    print("VP05_230_EXTERNAL_AUDIT",len(new),flush=True)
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
    added={tuple(x["target"]):decode(x["exact_rule"]) for x in previous["results"]}
    require(all(set(v)<=masters for v in added.values()),"Previous rules support")
    require(new=={tuple(k):decode(v) for k,v in previous["verified_external_rules"]},"External audit consistency")
    def final(row):return substitute(row,additional,eq,new,added)
    # Rebuild the precise quotient source rows, independently regenerating raw IBP.
    sources=quotient["sources"]
    by_index={r["index"]:r for r in sources}
    require(len(by_index)==len(sources)==2489 and sum(r["kind"]=="self_symmetry" for r in sources)==1,"Selected quotient sources")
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
        require(tuple(rec["seed"])==k and tuple(rec["derivative"])==ij and sector(k)&230==sector(k),"Source reference")
        original=raw(k,ij);require(original==decode(rec["raw"]),"Raw source regeneration")
        if mode=="saved":
            row=project(original,lambda j:normal(sector(k),j))
            require(row==decode(rec["row"]),"Saved source projection")
            # Quotient search reapplies known candidate rules even to the saved rows.
            row=project(row,lambda j:known.get(j,{j:F.one}))
        else:row=project(original,dynamic_normal)
        return final(row)
    refs=sorted(sources,key=lambda x:x["index"]);rows=[]
    for i,ref in enumerate(refs,1):
        rows.append(regenerate_res(ref))
        if i%200==0:
            w.j.check_host();print("VP05_230_FINAL_REGENERATE",i,len(refs),flush=True)
    expected_res=[]
    for n,pt in enumerate(POINTS):
        witness=quotient["witnesses"][n]
        require(witness["point"]==n and witness["candidate_only"],"Residual sample witness scope")
        by_weight={i:c for i,c in witness["weights"]}
        require(len(by_weight)==len(witness["weights"])==2489 and set(by_weight)==set(by_index),"Residual source support")
        check={RES:1}
        for ref,row in zip(refs,rows):
            c=by_weight[ref["index"]];require(0<c<pt[0],"Residual witness coefficient")
            axpy(check,{k:v for k,b in row.items() if (v:=mod_value(b,pt))},-c,pt[0])
        wanted=sparse(witness["remainder"],pt[0])
        require(check==wanted and set(wanted)<=masters,"Residual modular witness replay")
        expected_res.append(wanted)
    a=arithmetic.install(native.native_preflight())
    def make_progress(target):
        def progress(done,total,pivots):
            if done%25==0 or done==total:
                w.j.check_host();print("VP05_230_FINAL_EXACT_PROGRESS",json.dumps(dict(target=target,done=done,total=total,pivots=pivots)),flush=True)
        return progress
    residual=certificate_record(a,unit,native,RES,rows,refs,regenerate_res,expected_res,masters,make_progress(RES))
    print("VP05_230_FINAL_RESIDUAL",json.dumps({k:residual[k] for k in ("certificate_complete","source_count","support","samples")}),flush=True)
    results=[]
    dest=root/"vp05_stage5_remaining_230_final_exact_certificate";dest.mkdir(exist_ok=True)
    def save():
        w.b.r.check_pins(pins);w.j.check_host()
        result=dest/f"report_{time.time_ns()}.json"
        w.j.cov.save_report(result,dict(status=STATUS,residual=residual,results=results,
            completed_targets=sum(x["certificate_complete"] for x in results),evidence=pins,code_sha256=file_hash(__file__),
            conditional_on_pinned_substitutions=True,production_inserted=False,full_closure_proven=False,promotion_ready=False))
        print(STATUS,json.dumps(dict(residual_complete=residual["certificate_complete"],processed=len(results),
            completed_targets=sum(x["certificate_complete"] for x in results),path=str(result))),flush=True)
    save()
    if not residual["certificate_complete"]:return
    residual_rule={RES:decode(residual["exact_rule"])}
    del rows,refs
    source_file.cache_clear()
    def final_target(row):return substitute(final(row),residual_rule)
    for target in TARGETS:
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
        stage(next(x for x in top["sectors"] if x["sector"]==230),True)
        for item in joint["blocks"]:stage(item)
        prior=[[row] for row in current]
        for r in (additional,eq,new,added,residual_rule):
            prior,singular=apply_rules(prior,[target],masters,r);require(not singular,"Final substitution regularity")
        expected=[next(t for t in s["targets"] if tuple(t["target"])==target) for s in quotient["screens"]]
        require(all(prior[n][0]==sparse(expected[n]["remainder"],POINTS[n][0]) and set(prior[n][0])<=masters for n in range(2)),"Final sample replay")
        refs=sorted(records,key=lambda ref:(sector(ref[0]).bit_count(),sector(ref[0]),ref));rows=[records[ref] for ref in refs]
        def regen_target(ref):
            k,ij=ref
            return final_target(project(raw(k,ij),lambda j:normal(sector(k),j)))
        rec=certificate_record(a,unit,native,target,rows,refs,regen_target,[v[0] for v in prior],masters,make_progress(target))
        rec["stage_summaries"]=stages;results.append(rec)
        print("VP05_230_FINAL_TARGET",json.dumps({k:rec[k] for k in ("target","certificate_complete","source_count","support","samples")}),flush=True)
        save()


if __name__=="__main__":run()
