"""Re-evaluate selected final-sector quotient witnesses at independent points."""
import json
import sys
import time
import subprocess
from pathlib import Path
from functools import lru_cache
from fractions import Fraction
import sympy as sp
from examples.three_loop_stage5_vp05_remaining_230_exact_certificate import (
    TARGETS as TARGETS230, TARGET206, SHA as EXT_SHA, AFFINE_SHA, INTEGRATED_SHA, TOP_SHA, JOINT_SHA,
    CERT_SHA, F, decode, encode, project, require, file_hash, sparse, mod_value,
    axpy, sector, POINTS, geometry, substitute, apply_rules,
)
from examples.three_loop_stage5_vp05_remaining_external_symmetry import SHA as COUPLED_SHA, check_map, maps, gram_maps
from examples.three_loop_stage5_vp05_remaining_coupled_rank import Coupled
from examples.three_loop_stage5_vp05_local_affine_target_review import mapped_base,numerator_image
from examples.three_loop_stage5_vp05_203_independent_audit import parse,add_scaled
from examples.three_loop_stage5_vp05_remaining_joint_block import summarize

SHA="839e4ed4e0b617f0bdc8a2c4a5735e7a3d691d75c33c1f2696e00636263d4307"
FINAL_SHA="2d38c2b76efa6b13b75004fd04b76833895ba12ad6a4bf04d341a2d8b63e6266"
FINAL229_SHA="d24f0839f2c6e5f60d9e0243583fd30e102399e234334337182985d3061c50d4"
STATUS="VP05_LAST_SELECTED_POINT_AUDIT_NOT_RETENTION"
INPUT_STATUS="VP05_237_238_SYMMETRY_QUOTIENT_NOT_RETENTION"
REPORTS={
    237:("report_1798509264615499400.json","44b98d3881b3c923536b9ab0f2b4d04bdd4ad5d4e07292e72379c87581a03e85"),
    238:("report_1798509875481192400.json","156feb5e721f265159f213efa9c249ade654a689fcbfa63a83c3758f812285ae"),
}
# Same d,z as exceptional first point but a different prime; two new generic points.
AUDIT_POINTS=((1000033,7,17),(1000037,13,23),(1000039,17,29))
TARGETS={
    237:((1,0,1,1,0,1,1,2,0,0,0,0),(1,0,2,1,0,1,1,1,0,-4,0,0),
         (1,0,2,1,0,1,1,1,0,0,0,0),(2,0,1,1,0,1,1,1,0,-4,0,0)),
    238:((0,1,2,1,0,1,1,1,0,0,0,0),),
}


def check_receipt(q,sec):
    require(q["status"]==INPUT_STATUS and q["sector"]==sec and
            [tuple(k) for k in q["targets"]]==list(TARGETS[sec]),"Input quotient scope")
    sources={r["index"]:r for r in q["sources"]}
    require(len(sources)==len(q["sources"]) and all(0<=i<q["source_count"] for i in sources),"Source indices")
    expected={(n,k) for n in range(2) for k in TARGETS[sec]}
    require({(w["point"],tuple(w["target"])) for w in q["witnesses"]}==expected and len(q["witnesses"])==len(expected),"Witness scope")
    for w in q["witnesses"]:
        ids=[i for i,c in w["weights"]]
        require(len(ids)==len(set(ids)) and set(ids)<=sources.keys() and all(0<c<POINTS[w["point"]][0] for i,c in w["weights"]),"Witness coefficients")
    require(set(sources)=={i for w in q["witnesses"] for i,c in w["weights"]},"Selected source union")
    return sources

def evaluate_rows(point,masters,focus,rows,queries,check_host=lambda:None):
    e=Focus(point,masters,focus)
    for count,(i,row) in enumerate(rows.items(),1):
        e.insert(row,i)
        if count%300==0:check_host()
    witnesses=[]
    for k in queries:
        form,weights=e.form({k:1},True);check={k:1}
        for i,c in weights.items():axpy(check,rows[i],-c,e.p)
        require(check==form,"Selected witness replay")
        witnesses.append(dict(target=k,weights=sorted(weights.items()),remainder=sorted(form.items()),candidate_only=set(form)<=masters))
    relations=[]
    for rec in e.relation_examples:
        weights=e.expand({i:(-c)%e.p for i,c in rec["deps"]})
        weights[rec["index"]]=1
        row={}
        for i,c in weights.items():axpy(row,rows[i],c,e.p)
        require(row==dict(rec["row"]) and set(row)<=masters,"Candidate relation replay")
        relations.append(dict(weights=sorted(weights.items()),row=sorted(row.items())))
    return e,witnesses,relations

def descendant(k,sec):
    return sector(k)&sec==sector(k)


def checked_rules(receipt,masters,expected_targets):
    require(receipt["status"]=="VP05_229_FINAL_EXACT_CERTIFICATES_NOT_RETENTION" and
            receipt["completed_residuals"]==2 and receipt["completed_targets"]==9 and
            len(receipt["proof_artifacts"])==11,"229 complete receipt")
    records=receipt["residuals"]+receipt["results"]
    require(len(records)==11 and len({tuple(x["target"]) for x in records})==11 and
            {tuple(x["target"]) for x in receipt["results"]}==set(expected_targets) and len(expected_targets)==9 and all(sector(k)==229 for k in expected_targets) and
            {tuple(x["target"]) for x in receipt["residuals"]}=={(2,0,1,0,0,1,1,0,0,0,0,0),(1,0,1,0,0,1,2,1,0,0,0,0)},"229 target scope")
    require({tuple(x["target"]) for x in receipt["proof_artifacts"]}=={tuple(x["target"]) for x in records},"229 proof inventory")
    require(all(x["certificate_complete"] and x["candidate_only"] and x["source_replay_verified"] and
                x["independent_exact_combination_verified"] and len(x["samples"])==2 and all(x["samples"]) and
                not x["candidate_relations"] for x in records),"229 exact audits")
    rules={tuple(x["target"]):decode(x["exact_rule"]) for x in records}
    require(not set(rules)&masters and all(set(r)<=masters for r in rules.values()),"229 exact support")
    return rules


class Focus(Coupled):
    def _order(self,k):
        # Preserve the actual residual until every other nonmaster is removed.
        # In particular do not remove it before an auxiliary lower-sector key.
        return (k in self.masters,k in self.protected,-sector(k).bit_count(),-sum(abs(v) for v in k),k)


def symmetry_row(k,matched,coords,Y):
    img=numerator_image(k,mapped_base(k,matched),coords,Y,sp)
    row={k:F.one};add_scaled(row,img,-F.one)
    return img,row


def run(SEC):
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
    p229=root/"vp05_stage5_remaining_229_final_exact_certificate"/"report_1798505508800965100.json"
    final229=link.load_pin(p229,FINAL229_SHA)
    require(finalcert["status"]=="VP05_230_FINAL_EXACT_CERTIFICATES_NOT_RETENTION" and finalcert["completed_targets"]==3 and
            all(x["certificate_complete"] and x["source_replay_verified"] and x["independent_exact_combination_verified"] and all(x["samples"]) and not x["candidate_relations"] for x in [finalcert["residual"],*finalcert["results"]]),"Final 230 certificate scope")
    diagnostic=link.load_pin(dp,COUPLED_SHA);joint=link.load_pin(jp,JOINT_SHA);top=link.load_pin(tp,TOP_SHA)
    require(completed["completed_targets"]==2 and {tuple(x["target"]) for x in completed["results"]}==set(TARGETS230) and
            all(x["certificate_complete"] and x["source_replay_verified"] and x["independent_exact_combination_verified"] and all(x["samples"]) and not x["candidate_relations"] for x in completed["results"]),"230 exact certificate scope")
    pins=dict(finalcert["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Pin conflict");pins[p]=h
    qname,qsha=REPORTS[SEC]
    qp=root/"vp05_stage5_remaining_237_238_symmetry_quotient"/qname
    quotient=link.load_pin(qp,qsha);selected=check_receipt(quotient,SEC)
    for p,h in quotient["evidence"].items():pin(p,h)
    pin(qp,qsha)
    for p,h in final229["evidence"].items():pin(p,h)
    for item in final229["proof_artifacts"]:pin(item["path"],item["sha256"])
    pin(p229,FINAL229_SHA)
    for p,h in ((cp,CERT_SHA),(ep,EXT_SHA),(rp,SHA),(dp,COUPLED_SHA),(jp,JOINT_SHA),(tp,TOP_SHA),(fp,FINAL_SHA)):pin(p,h)
    for item in top["sectors"]+joint["blocks"]+diagnostic["generated_stages"]:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    keys=list(TARGETS[SEC])
    require(len(masters)==63 and not set(keys)&masters,"Target scope")
    base=[]
    for n,screen in enumerate(external["screens"]):
        require(tuple(screen["point"])==POINTS[n],"Point order")
        by_key={tuple(x["target"]):sparse(x["remainder"],POINTS[n][0]) for x in screen["targets"]}
        require(set(keys)<=set(by_key),"Target inventory")
        base.append([by_key[k] for k in keys])
    affine=link.load_pin(root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    known=read_rules(link,masters,integrated,affine)
    extra={tuple(k):decode(v) for k,v in cert["verified_residual_rules"]}
    extra[TARGET206]=decode(cert["exact_rule"])
    eq={tuple(k):decode(v) for k,v in cert["equivalence_rules"]}
    ext={tuple(k):decode(v) for k,v in completed["verified_external_rules"]}
    added={tuple(x["target"]):decode(x["exact_rule"]) for x in [*completed["results"],finalcert["residual"],*finalcert["results"]]}
    require(len(added)==6 and not set(added)&masters,"Six exact 230 rules")
    more=checked_rules(final229,masters,{tuple(x["target"]) for x in external["screens"][0]["targets"] if sector(x["target"])==229})
    require(not set(added)&set(more),"Distinct exact rules")
    added.update(more)
    del finalcert,completed,final229
    baseline,errors=apply_rules(base,keys,masters,added)
    require(not errors,"Baseline substitution regularity")
    residuals=set().union(*(set(r)-masters for rs in baseline for r in rs))
    FOCUS=set(keys)|residuals
    require(all(descendant(k,SEC) for k in FOCUS),"Remaining focus sector scope")
    print("VP05_LAST_BASELINE",json.dumps(dict(sector=SEC,residuals=sorted(residuals),screens=summarize(baseline,keys,masters))),flush=True)
    require(ext=={tuple(k):decode(v) for k,v in external["rules"]} and all(set(v)<=masters for v in [*extra.values(),*ext.values(),*added.values()]),"Exact substitutions scope")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    mom=[identity.f.a.momentum(x) for x in props];masses=[x.mass for x in props]
    vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(x) for x in identity.old.MOM]) for v in mom]
    require(all(sp.expand(v-sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)))==0 for v,row in zip(mom,vectors)),"Momentum linearity")
    gram=sp.Matrix([[identity.old.dot(i,j) for j in (3,4)] for i in (3,4)])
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
    dynamic=geometry(props,jr)
    @lru_cache(maxsize=32768)
    def normal(k,mode):
        if k in known:return known[k]
        if mode=="saved":return {k:F.one}
        tag,row=dynamic(k)
        return {k:F.one} if row is None else row
    @lru_cache(maxsize=65536)
    def reduction(k,mode):return substitute(normal(k,mode),extra,eq,ext,added)
    # Reuse the exact saved source projections, with lineage checked before evaluation.
    allowed={}
    for item in top["sectors"]+joint["blocks"]:allowed[item["path"]]=(item["sha256"],"saved",item["sector"])
    for item in diagnostic["generated_stages"]:allowed[item["path"]]=(item["sha256"],"new",item["sector"])
    @lru_cache(maxsize=8)
    def indexed(path,sha,mode):
        require(path in allowed and allowed[path][:2]==(sha,mode),"Source lineage")
        data=link.load_pin(Path(path),sha)
        field="exact_source_records" if mode=="saved" else "records"
        return {x["index"]:x for x in data[field]}
    # Rebuild the coordinates for only the selected symmetry maps, not thousands
    # of unused symmetry equations. Recompute and compare the exact row.
    verified_maps={}
    def symmetry(ref):
        mi=ref["map_index"];t=quotient["transforms"][mi];k=tuple(ref["key"])
        require(sector(k)==t["sector"] and descendant(k,SEC),"Symmetry source scope")
        if mi not in verified_maps:
            e=tuple(tuple(r) for r in t["external"])
            m=tuple(tuple(Fraction(c) for c in r) for r in t["mapping"])
            register(t["sector"],e,m,t["matched_lines"])
            rebuilt=transforms[-1]
            require(rebuilt["sector"]==t["sector"] and rebuilt["external"]==e and rebuilt["mapping"]==t["mapping"],"Map replay")
            require(all(sp.expand(a-sp.sympify(b))==0 for a,b in zip(rebuilt["coords"],t["coordinate_polynomials"])),"Coordinate replay")
            verified_maps[mi]=rebuilt
        image,row=symmetry_row(k,t["matched_lines"],verified_maps[mi]["coords"],Y)
        require(image==decode(ref["transformed"]) and row==decode(ref["row"]),"Exact symmetry replay")
        return ref["row"],"new"
    def row_items(ref):
        if ref["kind"]=="self_symmetry":return symmetry(ref)
        require(ref["kind"]=="ibp","Source kind")
        path,sha,mode=ref["source_path"],ref["source_sha256"],ref["projection"]
        r=indexed(path,sha,mode)[ref["source_index"]]
        k,ij=tuple(ref["seed"]),tuple(ref["derivative"])
        require(tuple(r["seed"])==k and tuple(r["derivative"])==ij and ij in kernel and sector(k)==allowed[path][2] and descendant(k,SEC),"Source reference scope")
        return r["row"] if mode=="saved" else r["raw"],mode
    coefficient=lru_cache(maxsize=32768)(parse)
    # Original point witnesses must replay using the exact same substitution
    # pipeline. The two extra generic points are then evaluated independently.
    queries=keys+sorted(residuals-set(keys))
    require(all(sp.isprime(pt[0]) for pt in AUDIT_POINTS),"Prime modulus")
    require(len(set(AUDIT_POINTS))==3 and not set(AUDIT_POINTS)&set(POINTS),"Distinct point scope")
    results=[]
    dest=root/"vp05_stage5_remaining_last_selected_point_audit";dest.mkdir(exist_ok=True)
    for n,pt in enumerate((*POINTS,*AUDIT_POINTS)):
        p=pt[0]
        @lru_cache(maxsize=65536)
        def ev(c):return mod_value(c,pt)
        rows={};singular=[]
        historical=n<2
        old=[x for x in quotient["witnesses"] if x["point"]==n] if historical else []
        needed={i for w0 in old for i,c in w0["weights"]} if historical else set(selected)
        for count,i in enumerate(sorted(needed),1):
            ref=selected[i];items,mode=row_items(ref)
            row={}
            try:
                for k,c in items:
                    k=tuple(k);v=ev(coefficient(c))
                    if v:axpy(row,{j:ev(b) for j,b in reduction(k,mode).items()},v,p)
            except (RuntimeError,ValueError) as exc:
                if not (str(exc)=="Singular source denominator at rank point" or isinstance(exc,ValueError) and "not invertible" in str(exc)):raise
                singular.append(i);continue
            rows[i]=row
            if count%300==0:
                w.j.check_host();print("VP05_LAST_POINT_ROWS",json.dumps(dict(sector=SEC,point=pt,done=count,total=len(needed))),flush=True)
        if historical:
            require(not singular,"Historical source singularity")
            for ww in old:
                check={tuple(ww["target"]):1}
                for i,c in ww["weights"]:axpy(check,rows[i],-c,p)
                require(check==sparse(ww["remainder"],p),"Historical witness replay")
            print("VP05_LAST_HISTORICAL_REPLAY",SEC,pt,len(old),flush=True)
        else:
            engine,witnesses,relations=evaluate_rows(pt,masters,FOCUS,rows,queries,w.j.check_host)
            rec=dict(point=pt,rank=len(engine.piv),candidate_relations=engine.relations,candidate_relation_examples=relations,singular_source_indices=singular,
                     targets=[x for x in witnesses if tuple(x["target"]) in keys],residuals=[x for x in witnesses if tuple(x["target"]) not in keys])
            results.append(rec)
            print("VP05_LAST_POINT_RESULT",json.dumps(dict(sector=SEC,point=pt,rank=rec["rank"],candidate_relations=rec["candidate_relations"],
                  singular=len(singular),target_candidate_only=sum(x["candidate_only"] for x in rec["targets"]),
                  residual_candidate_only=sum(x["candidate_only"] for x in rec["residuals"]))),flush=True)
            del engine
        ev.cache_clear();del rows
        w.j.check_host()
    w.b.r.check_pins(pins)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,sector=SEC,selected_sources=len(selected),input_quotient=str(qp),input_sha256=qsha,
        historical_witness_replay=True,points=results,baseline_residuals=sorted(residuals),evidence=pins,code_sha256=file_hash(__file__),
        production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(sector=SEC,path=str(result),points=[dict(point=r["point"],rank=r["rank"],relations=r["candidate_relations"],
        targets=sum(x["candidate_only"] for x in r["targets"]),residuals=sum(x["candidate_only"] for x in r["residuals"])) for r in results])),flush=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--sector",type=int,choices=tuple(TARGETS))
    args=parser.parse_args()
    for sec in (args.sector,) if args.sector else TARGETS:run(sec)

