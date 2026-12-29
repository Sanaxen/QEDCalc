"""Sector229 focused quotient protecting its two common residuals; no new IBP."""
import json
import sys
import time
import subprocess
from pathlib import Path
from functools import lru_cache
from collections import Counter
from fractions import Fraction
import sympy as sp
from examples.three_loop_stage5_vp05_remaining_230_exact_certificate import (
    TARGETS, TARGET206, SHA as EXT_SHA, AFFINE_SHA, INTEGRATED_SHA, TOP_SHA, JOINT_SHA,
    CERT_SHA, F, decode, encode, project, require, file_hash, sparse, mod_value,
    axpy, sector, POINTS, geometry, substitute,
)
from examples.three_loop_stage5_vp05_remaining_external_symmetry import SHA as COUPLED_SHA, check_map, maps, gram_maps
from examples.three_loop_stage5_vp05_remaining_coupled_rank import Coupled
from examples.three_loop_stage5_vp05_local_affine_target_review import mapped_base,numerator_image
from examples.three_loop_stage5_vp05_203_independent_audit import parse,add_scaled
from examples.three_loop_stage5_vp05_remaining_joint_block import summarize

SHA="839e4ed4e0b617f0bdc8a2c4a5735e7a3d691d75c33c1f2696e00636263d4307"
FINAL_SHA="2d38c2b76efa6b13b75004fd04b76833895ba12ad6a4bf04d341a2d8b63e6266"
STATUS="VP05_229_SYMMETRY_QUOTIENT_NOT_RETENTION"
RES=(2,0,1,0,0,1,1,0,0,0,0,0)
PARTNER=(1,0,2,0,0,1,1,0,0,0,0,0)
RES229=(1,0,1,0,0,1,2,1,0,0,0,0)
FOCUS={RES,RES229}
SEC=229
SYMMETRY_SECTORS={101,229}
MAX_MAPS_PER_SECTOR=8
MAX_KEYS_PER_MAP=500
MAX_DEGREE=3


class Focus(Coupled):
    def _order(self,k):
        # Preserve the actual residual until every other nonmaster is removed.
        # In particular do not remove it before an auxiliary lower-sector key.
        return (k in self.masters,k in self.protected,-sector(k).bit_count(),-sum(abs(v) for v in k),k)


def eligible(k):
    return sector(k) in SYMMETRY_SECTORS and sum(max(-v,0) for v in k)<=MAX_DEGREE


def symmetry_row(k,matched,coords,Y):
    img=numerator_image(k,mapped_base(k,matched),coords,Y,sp)
    row={k:F.one};add_scaled(row,img,-F.one)
    return img,row


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    from examples import three_loop_vp05_residual_identity as identity
    from examples.three_loop_stage5_vp05_remaining_top_batch import read_rules
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host();root=link.ROOT
    cp=root/"vp05_stage5_remaining_206_exact_certificate"/"report_1798497390726548000.json"
    ep=root/"vp05_stage5_remaining_external_symmetry"/"report_1798498939747999600.json"
    rp=root/"vp05_stage5_remaining_230_exact_certificate"/"report_1798499383555857100.json"
    dp=root/"vp05_stage5_remaining_coupled_rank"/"report_1798498247920222400.json"
    jp=root/"vp05_stage5_remaining_joint_block"/"report_1798495216241980000.json"
    tp=root/"vp05_stage5_remaining_top_batch"/"report_1798470530689013400.json"
    fp=root/"vp05_stage5_remaining_230_final_exact_certificate"/"report_1798501530816680000.json"
    cert=link.load_pin(cp,CERT_SHA);external=link.load_pin(ep,EXT_SHA);completed=link.load_pin(rp,SHA)
    finalcert=link.load_pin(fp,FINAL_SHA)
    require(finalcert["status"]=="VP05_230_FINAL_EXACT_CERTIFICATES_NOT_RETENTION" and finalcert["completed_targets"]==3 and
            all(x["certificate_complete"] and x["source_replay_verified"] and x["independent_exact_combination_verified"] and all(x["samples"]) and not x["candidate_relations"] for x in [finalcert["residual"],*finalcert["results"]]),"Final 230 certificate scope")
    diagnostic=link.load_pin(dp,COUPLED_SHA);joint=link.load_pin(jp,JOINT_SHA);top=link.load_pin(tp,TOP_SHA)
    require(completed["completed_targets"]==2 and {tuple(x["target"]) for x in completed["results"]}==set(TARGETS) and
            all(x["certificate_complete"] and x["source_replay_verified"] and x["independent_exact_combination_verified"] and all(x["samples"]) and not x["candidate_relations"] for x in completed["results"]),"230 exact certificate scope")
    pins=dict(finalcert["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Pin conflict");pins[p]=h
    for p,h in ((cp,CERT_SHA),(ep,EXT_SHA),(rp,SHA),(dp,COUPLED_SHA),(jp,JOINT_SHA),(tp,TOP_SHA),(fp,FINAL_SHA)):pin(p,h)
    for item in top["sectors"]+joint["blocks"]+diagnostic["generated_stages"]:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    require(len(masters)==63 and not (FOCUS|{PARTNER})&masters,"Residual scope")
    keys=[tuple(x["target"]) for x in external["screens"][0]["targets"] if sector(x["target"])==SEC and tuple(x["target"]) not in TARGETS]
    base=[]
    for n,s in enumerate(external["screens"]):
        require(tuple(s["point"])==POINTS[n],"Point order")
        rows=[sparse(x["remainder"],POINTS[n][0]) for x in s["targets"] if tuple(x["target"]) in keys]
        require(len(rows)==9 and all(RES in row and set(row)-masters<=FOCUS for row in rows) and sum(RES229 in row for row in rows)==7,"Nine targets share two residuals")
        base.append(rows)
    affine=link.load_pin(root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    known=read_rules(link,masters,integrated,affine)
    extra={tuple(k):decode(v) for k,v in cert["verified_residual_rules"]}
    extra[TARGET206]=decode(cert["exact_rule"])
    eq={tuple(k):decode(v) for k,v in cert["equivalence_rules"]}
    ext={tuple(k):decode(v) for k,v in completed["verified_external_rules"]}
    added={tuple(x["target"]):decode(x["exact_rule"]) for x in [*completed["results"],finalcert["residual"],*finalcert["results"]]}
    require(len(added)==6 and not set(added)&masters,"Six exact 230 rules")
    del finalcert,completed
    require(ext=={tuple(k):decode(v) for k,v in external["rules"]} and all(set(v)<=masters for v in [*extra.values(),*ext.values(),*added.values()]),"Exact substitutions scope")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    mom=[identity.f.a.momentum(x) for x in props];masses=[x.mass for x in props]
    vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(x) for x in identity.old.MOM]) for v in mom]
    require(all(sp.expand(v-sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)))==0 for v,row in zip(mom,vectors)),"Momentum linearity")
    gram=sp.Matrix([[identity.old.dot(i,j) for j in (3,4)] for i in (3,4)])
    rec=next(x["best"] for x in external["best"] if tuple(x["key"])==RES)
    require(decode(rec["transformed"])=={PARTNER:F.one},"Saved residual symmetry")
    E=tuple(tuple(r) for r in rec["external"]);mapping=tuple(tuple(Fraction(c) for c in r) for r in rec["mapping"])
    matched=rec["matched_lines"]
    check_map(RES,PARTNER,vectors,masses,gram,E,mapping,matched)
    X=list(identity.old.X);Y=sp.symbols("Y0:12")
    polys=[identity.polynomial(v,m) for v,m in zip(mom,masses)]
    A=sp.Matrix(polys).jacobian(X);require(A.shape==(12,12) and A.det()!=0,"Coordinate basis")
    offsets=sp.Matrix(polys)-A*sp.Matrix(X)
    require(all(not sp.expand(v).has(*X) for v in offsets),"Affine basis")
    xmap=dict(zip(X,A.inv()*(sp.Matrix(Y)-offsets)))
    transforms=[];seen_maps=set()
    def register(sec,E,mapping,matched):
        key=(sec,E,mapping)
        if key in seen_maps:return
        if sp.Matrix(mapping).col_join(sp.zeros(2,3).row_join(sp.Matrix(E)))==sp.eye(5):return
        scalar=tuple(int(bool(sec&1<<i)) for i in range(12))
        check_map(scalar,scalar,vectors,masses,gram,E,mapping,matched)
        seen_maps.add(key)
        T=sp.Matrix(mapping).col_join(sp.zeros(2,3).row_join(sp.Matrix(E)))
        sub={k:sum(T[i,j]*v for j,v in enumerate(identity.old.MOM)) for i,k in enumerate(identity.old.MOM)}
        coords=tuple(sp.expand(identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m).subs(xmap,simultaneous=True)) for v,m in zip(mom,masses))
        require(all(not q.has(*X) and sp.Poly(q,*Y).total_degree()<=1 for q in coords),"Numerator coordinates")
        require(all(sp.expand(coords[i]-Y[j])==0 for i,j,s in matched),"Denominator polynomials")
        # Verify the inverse coordinate map directly instead of assuming involution.
        inv=T.inv()
        isub={k:sum(inv[i,j]*v for j,v in enumerate(identity.old.MOM)) for i,k in enumerate(identity.old.MOM)}
        inverse=tuple(sp.expand(identity.polynomial(sp.expand(v.subs(isub,simultaneous=True)),m).subs(xmap,simultaneous=True)) for v,m in zip(mom,masses))
        require(all(sp.expand(c.subs(dict(zip(Y,inverse)),simultaneous=True)-y)==0 for c,y in zip(coords,Y)),"Coordinate inverse")
        transforms.append(dict(sector=sec,external=E,mapping=[[str(c) for c in r] for r in mapping],matched_lines=matched,
                               coordinate_polynomials=[str(c) for c in coords],coords=coords))
    register(101,E,mapping,matched)
    require(symmetry_row(RES,matched,transforms[0]["coords"],Y)[0]=={PARTNER:F.one},"Scalar symmetry replay")
    dynamic=geometry(props,jr)
    @lru_cache(maxsize=32768)
    def normal(k,mode):
        if k in known:return known[k]
        if mode=="saved":return {k:F.one}
        tag,row=dynamic(k)
        return {k:F.one} if row is None else row
    @lru_cache(maxsize=65536)
    def reduction(k,mode):return substitute(normal(k,mode),extra,eq,ext,added)
    @lru_cache(maxsize=65536)
    def ev(n,c):return mod_value(c,POINTS[n])
    coefficient=lru_cache(maxsize=32768)(parse)
    engines=[Focus(pt,masters,FOCUS) for pt in POINTS]
    refs=[];rows=[[],[]];seen=set();inventory=set(FOCUS)|{PARTNER};singular=[[],[]];symrecords=[]
    def insert(items,ref,mode):
        idx=len(refs);refs.append(dict(index=idx,**ref))
        inventory.update(tuple(k) for k,c in items if eligible(tuple(k)))
        for n,e in enumerate(engines):
            out={}
            try:
                for k,c in items:
                    k=tuple(k);v=ev(n,coefficient(c))
                    if v:axpy(out,{j:ev(n,b) for j,b in reduction(k,mode).items()},v,e.p)
            except (RuntimeError,ValueError) as exc:
                if not (str(exc)=="Singular source denominator at rank point" or isinstance(exc,ValueError) and "not invertible" in str(exc)):raise
                singular[n].append(idx);out={}
            rows[n].append(out);e.insert(out,idx)
    def state(label):
        forms=[[e.form({k:1})[0] for k in sorted(FOCUS)] for e in engines]
        print(label,json.dumps(dict(rows=len(refs),symmetry_rows=len(symrecords),points=[dict(rank=len(e.piv),
             candidate_only=sum(set(f)<=masters for f in fs),residuals=len(set().union(*map(set,fs))-masters),
             candidate_relations=e.relations) for e,fs in zip(engines,forms)])),flush=True)
        return all(set(f)<=masters for fs in forms for f in fs)
    sym_seen=set()
    def add_sym(k,mi):
        if (k,mi) in sym_seen:return
        sym_seen.add((k,mi))
        t=transforms[mi];require(sector(k)==t["sector"],"Symmetry source sector")
        img,row=symmetry_row(k,t["matched_lines"],t["coords"],Y)
        if not row:return
        ref=dict(kind="self_symmetry",map_index=mi,key=k,transformed=encode(img),row=encode(row))
        symrecords.append(ref);insert(ref["row"],ref,"new")
    add_sym(RES,0)
    # Previously retained full original-sector and lower-sector source witnesses.
    inventories=[(x,"saved","exact_source_records") for x in top["sectors"]+joint["blocks"]]
    inventories += [(x,"new","records") for x in diagnostic["generated_stages"]]
    inventories=[(x,m,f) for x,m,f in inventories if x["sector"]&SEC==x["sector"]]
    inventories.sort(key=lambda t:(t[0]["sector"].bit_count(),t[0]["sector"],t[1]))
    for item,mode,field in inventories:
        data=link.load_pin(Path(item["path"]),item["sha256"])
        for rec in data[field]:
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            if (k,ij) in seen:continue
            seen.add((k,ij))
            insert(rec["row"] if mode=="saved" else rec["raw"],dict(kind="ibp",seed=k,derivative=ij,
                source_path=item["path"],source_sha256=item["sha256"],source_index=rec["index"],projection=mode),mode)
        state("VP05_229_QUOTIENT_REUSE");w.j.check_host()
    # Only if the initial rowspace is insufficient, add a bounded inventory
    # of exact within-sector maps for 101 and 229, with fixed or Gram-preserving externals.
    if not state("VP05_229_QUOTIENT_INITIAL"):
        for sec in sorted(SYMMETRY_SECTORS):
            scalar=tuple(int(bool(sec&1<<i)) for i in range(12))
            for e in gram_maps(gram):
                for m,lines in maps(scalar,scalar,vectors,masses,e):
                    if sum(t["sector"]==sec for t in transforms)>=MAX_MAPS_PER_SECTOR:break
                    register(sec,e,m,lines)
                if sum(t["sector"]==sec for t in transforms)>=MAX_MAPS_PER_SECTOR:break
        for mi,t in enumerate(transforms):
            keys0=sorted((k for k in inventory if sector(k)==t["sector"]),key=lambda k:(k not in FOCUS,sum(abs(v) for v in k),k))
            for i,k in enumerate(keys0[:MAX_KEYS_PER_MAP],1):
                add_sym(k,mi)
                if i%100==0:w.j.check_host()
            if state("VP05_229_QUOTIENT_SYMMETRY"):break
    state("VP05_229_QUOTIENT_FINAL")
    rem=[];witnesses=[];used=set();target_forms=[]
    for n,e in enumerate(engines):
        forms={}
        for k in sorted(FOCUS):
            form,weights=e.form({k:1},True);check={k:1}
            for i,c in weights.items():axpy(check,rows[n][i],-c,e.p)
            require(check==form,"Residual witness replay")
            used.update(weights);forms[k]=form
            witnesses.append(dict(point=n,residual=k,weights=sorted(weights.items()),remainder=sorted(form.items()),candidate_only=set(form)<=masters))
        rem.append(forms)
        # Simultaneous substitution of each original residual, not sequential
        # rewriting that could cancel or duplicate another residual.
        out=[]
        for b in base[n]:
            rr={}
            for k,c in b.items():axpy(rr,forms.get(k,{k:1}),c,e.p)
            out.append(rr)
        target_forms.append(out)
    screens=summarize(target_forms,keys,masters)
    w.b.r.check_pins(pins);w.j.check_host()
    dest=root/"vp05_stage5_remaining_229_symmetry_quotient";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,residuals=sorted(FOCUS),partner=PARTNER,transforms=[{k:v for k,v in t.items() if k!="coords"} for t in transforms],source_count=len(refs),symmetry_count=len(symrecords),
        sources=[refs[i] for i in sorted(used)],witnesses=witnesses,screens=screens,
        both_residual_candidate_only=all(set(f)<=masters for fs in rem for f in fs.values()),candidate_relations=[e.relations for e in engines],
        singular_source_indices=singular,evidence=pins,code_sha256=file_hash(__file__),
        production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(rows=len(refs),symmetry_rows=len(symrecords),both_residual_candidate_only=all(set(f)<=masters for fs in rem for f in fs.values()),
        candidate_relations=[e.relations for e in engines],points=[{k:v for k,v in s.items() if k!="targets"} for s in screens],path=str(result))),flush=True)


if __name__=="__main__":run()
