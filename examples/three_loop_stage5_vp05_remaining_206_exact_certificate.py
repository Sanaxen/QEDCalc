"""Audit positive-power equivalences and construct/replay the sector206 certificate."""
import json
import sys
import time
import subprocess
from pathlib import Path
from functools import lru_cache
from collections import defaultdict,Counter
from fractions import Fraction
from examples.three_loop_stage5_vp05_remaining_top_batch import (
    SHA as AFFINE_SHA, INTEGRATED_SHA, read_rules, POINTS, sector, geometry,
    F, decode, encode, project, require, file_hash,
)
from examples.three_loop_stage5_vp05_remaining_joint_block import (
    SHA as TOP_SHA, sparse, summarize,
)
from examples.three_loop_stage5_vp05_remaining_residual_exact import (
    SHA as JOINT_SHA, apply_rules,
)
from examples.three_loop_stage5_vp05_203_independent_audit import mod_value
from examples.three_loop_stage5_vp05_205_top_witness import axpy
from examples.three_loop_stage5_vp05_205_integrated_review import det3

SHA="f16a78e1ff286e40198df447a3ca972af00ed1e14090dba3addf3d7dc49702b0"
TARGET=(0,1,2,1,0,0,1,1,0,0,0,0)
STATUS="VP05_206_EXACT_CERTIFICATE_NOT_RETENTION"


def check_map(rec,vectors,masses):
    """Independently verify the full positive-power affine identity."""
    src=tuple(rec["key"]);img=decode(rec["transformed"])
    require(len(img)==1 and next(iter(img.values()))==F.one,"Single integral identity")
    dst=next(iter(img))
    require(len(src)==len(dst)==12 and all(x>=0 for x in src+dst),"Positive powers")
    mapping=tuple(tuple(Fraction(x) for x in r) for r in rec["mapping"])
    require(len(mapping)==3 and all(len(r)==5 for r in mapping) and abs(det3([r[:3] for r in mapping]))==1,"Unit Jacobian")
    matched=rec["matched_lines"];sl=[i for i,j,s in matched];dl=[j for i,j,s in matched]
    require(sorted(sl)==[i for i,v in enumerate(src) if v>0] and sorted(dl)==[i for i,v in enumerate(dst) if v>0],"Line bijection")
    for i,j,s in matched:
        require(s in (-1,1) and src[i]==dst[j] and masses[i]==masses[j],"Mass/power match")
        v=vectors[i];q=tuple(sum(v[h]*mapping[h][c] for h in range(3))+(v[c] if c>=3 else 0) for c in range(5))
        require(q==tuple(s*v for v in vectors[j]),"Independent momentum identity")
    return src,dst


def components(edges):
    g=defaultdict(set)
    for a,b in edges:g[a].add(b);g[b].add(a)
    out={}
    for k in sorted(g):
        if k in out:continue
        seen={k};todo=[k]
        while todo:
            for j in g[todo.pop()]-seen:seen.add(j);todo.append(j)
        for j in seen:out[j]=frozenset(seen)
    return out


def choose_rules(comps,masters,unknowns):
    rules={}
    for k in sorted(unknowns):
        group=comps.get(k,{k});candidates=group&masters
        require(len(candidates)<=1,"Distinct candidate masters identified by symmetry")
        # Keep a representative present in the original residual unless it is a master.
        j=next(iter(candidates)) if candidates else min(group&unknowns,key=lambda x:(sector(x).bit_count(),sector(x),x))
        if j!=k:rules[k]={j:F.one}
    return rules


def native_axpy(a,out,row,c):
    for k,v in row.items():
        delta=a.multiply(c,v)
        q=a.add(out[k],delta) if k in out else delta
        if q[0]:out[k]=q
        else:out.pop(k,None)


def neg(c):return (-c[0],c[1])


def exact_certificate(a,unit,rows,masters,target,progress):
    """Generic exact echelon with source-combination DAG; no sampled pivots."""
    order=lambda k:(k in masters,k==target,-sector(k).bit_count(),-sum(abs(v) for v in k),k)
    piv={};nodes={};relations=[]
    one=(a.one,a.one)
    for i,source in enumerate(rows):
        row={k:a.native(v) for k,v in source.items()};deps=[]
        while row:
            k=min(row,key=order)
            if k in masters:
                relations.append(row);break
            if k in piv:
                idx,pivot=piv[k];deps.append((idx,row[k]));unit.eliminate_step(a,row,k,pivot)
            else:
                c=row[k];inv=(c[1],c[0]);piv[k]=(i,unit.normalize(a,row,k));nodes[i]=(inv,deps);break
        progress(i+1,len(rows),len(piv))
    row={target:one};out={};weights={}
    while row:
        k=min(row,key=order)
        if k not in piv:out[k]=row.pop(k)
        else:
            idx,pivot=piv[k];native_axpy(a,weights,{idx:one},row[k]);unit.eliminate_step(a,row,k,pivot)
    for idx in reversed(nodes):
        c=weights.get(idx)
        if c is None:continue
        inv,deps=nodes[idx];c=a.multiply(c,inv);weights[idx]=c
        for prev,v in deps:native_axpy(a,weights,{prev:v},neg(c))
    return out,weights,relations


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    from examples import three_loop_vp05_residual_identity as identity
    from examples import three_loop_stage5_vp05_205_independent_audit as audit205
    from examples import three_loop_stage5_vp05_203_uv_exact_unit as unit
    from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as arithmetic
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host();root=link.ROOT
    path=root/"vp05_stage5_remaining_residual_exact"/"report_1798496293764625000.json"
    residual=link.load_pin(path,SHA)
    require(residual["status"]=="VP05_REMAINING_RESIDUAL_EXACT_RULES_NOT_RETENTION" and residual["both_candidate_only"]==1 and len(residual["rules"])==7,"Residual scope")
    jointpath=root/"vp05_stage5_remaining_joint_block"/"report_1798495216241980000.json"
    joint=link.load_pin(jointpath,JOINT_SHA)
    toppath=root/"vp05_stage5_remaining_top_batch"/"report_1798470530689013400.json"
    top=link.load_pin(toppath,TOP_SHA)
    systempath=root/"vp05_stage5_205_exact_system"/"report_1798421539104446300.json"
    system=link.load_pin(systempath,audit205.SYSTEM_SHA)
    pins=dict(residual["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Pin conflict");pins[p]=h
    for p,h in ((path,SHA),(jointpath,JOINT_SHA),(toppath,TOP_SHA),(systempath,audit205.SYSTEM_SHA)):pin(p,h)
    for item in joint["blocks"]+top["sectors"]:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    require(len(masters)==63 and TARGET not in masters,"Master scope")
    affine=link.load_pin(root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    known=read_rules(link,masters,integrated,affine)
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    mom=[identity.f.a.momentum(x) for x in props]
    vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(x) for x in identity.old.MOM]) for v in mom]
    require(all(identity.sp.expand(v-sum(identity.sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)))==0 for v,row in zip(mom,vectors)),"Momentum linearity")
    masses=[x.mass for x in props];edges=[]
    for rec in residual["maps"]:edges.append(check_map(rec,vectors,masses))
    optional=0
    for item in residual["best"]:
        rec=item["best"]
        if rec is None or any(x<0 for x in rec["key"]):continue
        if len(rec["transformed"])==1 and rec["transformed"][0][1]=="1":
            edges.append(check_map(rec,vectors,masses));optional+=1
    for item in system["scalar_proofs"]:
        k,r=audit205.verify_affine(item,props,identity)
        require(len(r)==1 and next(iter(r.values()))==F.one,"Scalar rule scope");edges.append((k,next(iter(r))))
    comps=components(edges)
    new={tuple(k):decode(v) for k,v in residual["rules"]}
    require(all(len(v)==1 and next(iter(v.values()))==F.one and set(v)<=masters and next(iter(v)) in comps.get(k,()) for k,v in new.items()),"Seven rules independent affine connectivity")
    # Canonicalize unresolved positive-power equivalences, without pretending
    # that a noncandidate representative is itself a master.
    keys=[tuple(x["target"]) for x in residual["screens"][0]["targets"]];base=[]
    for n,s in enumerate(residual["screens"]):
        require(tuple(s["point"])==POINTS[n] and [tuple(x["target"]) for x in s["targets"]]==keys,"Residual key scope")
        base.append([sparse(x["remainder"],POINTS[n][0]) for x in s["targets"]])
    unknowns={k for rows in base for row in rows for k in row if k not in masters}
    eqrules=choose_rules(comps,masters,unknowns)
    eqbase,singular=apply_rules(base,keys,masters,eqrules);require(not singular,"Unit equivalence")
    screens=summarize(eqbase,keys,masters)
    print("VP05_206_EQUIVALENCE_AUDIT",json.dumps(dict(verified_maps=len(residual["maps"]),optional_maps=optional,
        audited_rules=len(new),equivalence_rules=len(eqrules),points=[{k:v for k,v in s.items() if k!="targets"} for s in screens])),flush=True)
    # Extract only the source rows used in the two sample witnesses for TARGET.
    def raw(k,ij):
        require(ij in kernel,"Derivative scope")
        row=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in row.items() if v!=0}
    dynamic=geometry(props,jr)
    @lru_cache(maxsize=32768)
    def normal(sec,k):
        if k in known:return known[k]
        if sector(k)==sec:return {k:F.one}
        tag,out=dynamic(k)
        return {k:F.one} if out is None else out
    current=[{TARGET:1} for _ in POINTS];records={};stage_summaries=[]
    def stage(item,topstage=False):
        data=link.load_pin(Path(item["path"]),item["sha256"]);sec=item["sector"]
        if topstage:
            forms=[next(f for f in s["targets"] if tuple(f["target"])==TARGET) for s in data["screens"]]
        else:
            forms=[next(f for f in data["forms"] if f["point"]==n and f["target"]==keys.index(TARGET)) for n in range(2)]
        use={idx for f in forms for idx,c in f["weights"]}
        indexed={x["index"]:x for x in data["exact_source_records"]}
        require(use<=set(indexed),"Witness source indices")
        rows={}
        for idx in sorted(use):
            rec=indexed[idx];k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            require(sector(k)==sec,"Source sector")
            original=raw(k,ij);require(original==decode(rec["raw"]),"Source regeneration")
            row=project(original,lambda j:normal(sec,j))
            require(row==decode(rec["row"]),"Source substitution replay")
            rows[idx]=row
            ref=(k,ij);final=project(row,lambda j:new.get(j,{j:F.one}))
            if ref in records:require(records[ref]==final,"Duplicate exact source disagreement")
            else:records[ref]=final
        for n,f in enumerate(forms):
            pt=POINTS[n];out=dict(current[n])
            for idx,c in f["weights"]:
                require(0<c<pt[0],"Witness coefficient")
                axpy(out,{k:v for k,a in rows[idx].items() if (v:=mod_value(a,pt))},-c,pt[0])
            require(out==sparse(f["remainder"],pt[0]),"Stage witness replay")
            current[n]=out
        if use:
            stage_summaries.append(dict(sector=sec,topstage=topstage,sources=len(use),path=item["path"],sha256=item["sha256"]))
            print("VP05_206_SOURCE_STAGE",sec,len(use),len(records),flush=True)
        w.j.check_host()
    stage(next(x for x in top["sectors"] if x["sector"]==206),True)
    for item in joint["blocks"]:stage(item)
    prior,_=apply_rules([[v] for v in current],[TARGET],masters,new)
    expected=[next(t for t in s["targets"] if tuple(t["target"])==TARGET) for s in residual["screens"]]
    require(all(prior[n][0]==sparse(expected[n]["remainder"],POINTS[n][0]) and set(prior[n][0])<=masters for n in range(2)),"Final sample witness")
    refs=sorted(records,key=lambda ref:(sector(ref[0]).bit_count(),sector(ref[0]),ref))
    rows=[records[ref] for ref in refs]
    a=arithmetic.install(native.native_preflight())
    def progress(done,total,pivots):
        if done%25==0 or done==total:
            w.j.check_host();print("VP05_206_EXACT_PROGRESS",json.dumps(dict(done=done,total=total,pivots=pivots)),flush=True)
    out,weights,relations=exact_certificate(a,unit,rows,masters,TARGET,progress)
    result_row=decode(native.canonical_row(a,out))
    # Independent direct sum of regenerated original IBP equations, rather than
    # repeating pivot elimination. Verify generic equality over QQ(d,z).
    check={TARGET:(a.one,a.one)}
    native_axpy(a,check,out,(-a.one,a.one))
    for i,c in sorted(weights.items()):
        k,ij=refs[i];row=project(project(raw(k,ij),lambda j:normal(sector(k),j)),lambda j:new.get(j,{j:F.one}))
        require(row==rows[i],"Independent source regeneration")
        native_axpy(a,check,{j:a.native(v) for j,v in row.items()},neg(c))
    require(not check,"Independent exact linear combination")
    sample=[]
    for n,pt in enumerate(POINTS):
        try:sample.append({k:v for k,c in result_row.items() if (v:=mod_value(c,pt))}==prior[n][0])
        except (RuntimeError,ValueError,ZeroDivisionError):sample.append(None)
    complete=set(result_row)<=masters and all(sample) and not relations
    w.b.r.check_pins(pins);w.j.check_host()
    dest=root/"vp05_stage5_remaining_206_exact_certificate";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,target=TARGET,exact_rule=encode(result_row),candidate_only=set(result_row)<=masters,
        source_replay_verified=True,independent_exact_combination_verified=True,samples=sample,certificate_complete=complete,
        source_count=len(refs),support=len(weights),source_records=[dict(index=i,seed=k,derivative=ij,row=encode(rows[i])) for i,(k,ij) in enumerate(refs)],
        weights=native.canonical_row(a,{(i,):c for i,c in weights.items()}),candidate_relations=[native.canonical_row(a,r) for r in relations],
        stage_summaries=stage_summaries,verified_affine_edges=edges,verified_residual_rules=[[k,encode(v)] for k,v in sorted(new.items())],
        equivalence_rules=[[k,encode(v)] for k,v in sorted(eqrules.items())],screens=screens,evidence=pins,
        code_sha256=file_hash(__file__),conditional_on_pinned_substitutions=True,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(certificate_complete=complete,sources=len(refs),support=len(weights),terms=len(result_row),
         samples=sample,points=[{k:v for k,v in s.items() if k!="targets"} for s in screens],path=str(result))),flush=True)


if __name__=="__main__":run()
