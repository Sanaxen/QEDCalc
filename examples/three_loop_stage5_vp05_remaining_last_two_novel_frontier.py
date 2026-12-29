"""Novel-seed frontier for the two remaining VP05 targets; modular only."""
import json
import hashlib
import os
import sys
import time
import subprocess
from collections import Counter
from pathlib import Path
from functools import lru_cache
from fractions import Fraction
import sympy as sp
from examples.three_loop_stage5_vp05_remaining_230_exact_certificate import (
    TARGETS as TARGETS230, TARGET206, SHA as EXT_SHA, AFFINE_SHA, INTEGRATED_SHA, TOP_SHA, JOINT_SHA,
    CERT_SHA, F, decode, encode, project, require, file_hash, sparse, mod_value,
    axpy, sector, geometry, substitute,
)
from examples.three_loop_stage5_vp05_remaining_external_symmetry import SHA as COUPLED_SHA, check_map, maps, gram_maps
from examples.three_loop_stage5_vp05_remaining_coupled_rank import Coupled, valid_seed
from examples.three_loop_stage5_vp05_local_affine_target_review import mapped_base,numerator_image
from examples.three_loop_stage5_vp05_203_independent_audit import parse,add_scaled
from examples.three_loop_stage5_vp05_remaining_237_three_exact_certificate import (
    STATUS as CERT237_STATUS, TARGETS as CERT237_TARGETS, RES as RES109, GENERIC_POINTS as POINTS,
)
from examples.three_loop_stage5_vp05_remaining_last_selected_point_audit import STATUS as AUDIT_STATUS

SHA="839e4ed4e0b617f0bdc8a2c4a5735e7a3d691d75c33c1f2696e00636263d4307"
FINAL_SHA="2d38c2b76efa6b13b75004fd04b76833895ba12ad6a4bf04d341a2d8b63e6266"
FINAL229_SHA="d24f0839f2c6e5f60d9e0243583fd30e102399e234334337182985d3061c50d4"
STATUS="VP05_LAST_TWO_NOVEL_FRONTIER_NOT_RETENTION"
PREVIOUS_STATUS="VP05_LAST_TWO_FOCUSED_GENERIC_NOT_RETENTION"
PREVIOUS_CODE="4d91130572c39c2d4f63dd5210b8c89a7d78a0ce2cf9e7ec2ddf28102755959a"
PREVIOUS_REPORTS={
    237:("report_1798515853577197500.json","77fd3a1601b436fdcc08313ba61a8414d587ad940e3abee71767d84f39c34567"),
    238:("report_1798516457021212000.json","b72d80ddea57237679201d2bcd99d606a83026f02d7831bf49ac56a2dfa43a99"),
}
CERT237_SHA="d878c84155585bb3ffd81a61b19148b508d1f8aa43e82c7d8ac6376d502e5a91"
CERT237_REPORT="report_1798513879646346000.json"
CERT237_CODE="434b174c6e6f9e206e3b0e3fc77b1c05c071d6df058bea1e2d4bb5ac5893165d"
AUDIT_REPORTS={
    237:("report_1798510666397296200.json","d5ceb4959eaab2c664c5944d8bc04cc80e1e71974411f791bb5cc352fd5abbd0"),
    238:("report_1798510714783629800.json","2a94abcf0709f294037fecf6f829b48af5fedca2314c6a788f0654bf911543cc"),
}
TARGETS={
    237:((2,0,1,1,0,1,1,1,0,-4,0,0),),
    238:((0,1,2,1,0,1,1,1,0,0,0,0),),
}
RESIDUALS={
    237:((2,0,1,0,0,1,1,2,0,-3,0,0),(2,0,1,0,0,1,2,1,0,-3,0,0)),
    238:((0,2,0,1,0,1,1,1,0,0,0,0),(0,2,0,1,0,2,1,2,0,0,0,0)),
}
MAX_NEW_SEEDS=240
BATCH_SEEDS=40
MAX_DISTANCE=4
MAX_MAPS_PER_SECTOR=8
MAX_KEYS_PER_MAP=500
MAX_DEGREE=4


def verify_237_receipt(receipt,masters):
    require(receipt["status"]==CERT237_STATUS and receipt["completed_residuals"]==1 and
            receipt["completed_targets"]==3 and receipt["code_sha256"]==CERT237_CODE and
            receipt["conditional_on_pinned_substitutions"] and not receipt["production_inserted"] and
            not receipt["full_closure_proven"] and not receipt["promotion_ready"],"237 receipt scope")
    records=receipt["residuals"]+receipt["results"]
    expected=(RES109,*CERT237_TARGETS)
    require(tuple(tuple(x["target"]) for x in records)==expected and
            tuple(tuple(x["target"]) for x in receipt["proof_artifacts"])==expected and
            len({x["path"] for x in receipt["proof_artifacts"]})==4,"237 exact inventory")
    require(all(receipt["evidence"].get(x["path"])==x["sha256"] for x in receipt["proof_artifacts"]),"237 proof pins")
    require(all(x["certificate_complete"] and x["candidate_only"] and x["source_replay_verified"] and
                x["independent_exact_combination_verified"] and x["samples"]==[True,True] and
                tuple(tuple(p) for p in x["sample_points"])==POINTS and
                not x["candidate_relations"] and 0<x["support"]<=x["source_count"] for x in records),"237 exact checks")
    out={tuple(x["target"]):decode(x["exact_rule"]) for x in records}
    require(not set(out)&masters and all(set(r)<=masters for r in out.values()),"237 protected candidates")
    return out


def frontier_scope(sec):
    # 237 already projects into a two-dimensional lower229 residual;
    # 238 lower234 is candidate-only and the outstanding integral is top238.
    if sec==237:return 229,set(RESIDUALS[237])
    if sec==238:return 238,set(TARGETS[238])
    raise ValueError("Unexpected sector")


def frontier_valid(k,sec):
    return (len(k)==12 and sector(k)==sec and sum(max(v,0) for v in k)<=10 and
            sum(max(-v,0) for v in k)<=(3 if sec==238 else 7))


def novel_plan(sec,focus,seen,derivatives,limit=MAX_NEW_SEEDS):
    """Breadth-first local frontier, count only seeds with unseen derivatives."""
    require(focus and all(frontier_valid(k,sec) for k in focus),"Focus seed scope")
    require(derivatives and limit>=0,"Frontier bound")
    visited=set(focus);layer=set(focus);out=[]
    axes={i for k in focus for i,v in enumerate(k) if v<0}
    # Within each distance, favor the original numerator axis and nearby dots,
    # but don't restrict the numerator to that axis.
    def order(k):
        return (sum(-v for i,v in enumerate(k) if v<0 and i not in axes),
                sum(abs(v) for v in k),k)
    for distance in range(MAX_DISTANCE+1):
        for k in sorted(layer,key=order):
            if len(out)>=limit:return out
            if any((k,ij) not in seen for ij in derivatives):out.append(k)
        if distance==MAX_DISTANCE:break
        nxt=set()
        for k in layer:
            for i in range(12):
                for d in (-1,1):
                    j=list(k);j[i]+=d;j=tuple(j)
                    if j not in visited and frontier_valid(j,sec):nxt.add(j)
        visited.update(nxt);layer=nxt
    return out


def validate_prior(receipt,sec,masters):
    require(receipt["status"]==PREVIOUS_STATUS and receipt["sector"]==sec and
            receipt["code_sha256"]==PREVIOUS_CODE and not receipt["clean_generic_screen"] and
            receipt["both_candidate_only"]==0 and receipt["candidate_relations"]==[0,0] and
            receipt["singular_source_indices"]==[[],[]] and not receipt["candidate_relation_examples"] and
            not receipt["production_inserted"] and not receipt["full_closure_proven"] and
            not receipt["promotion_ready"],"Prior focused screen scope")
    require(tuple(map(tuple,receipt["targets"]))==TARGETS[sec] and
            set(map(tuple,receipt["baseline_residuals"]))==set(RESIDUALS[sec]) and
            tuple(tuple(x["point"]) for x in receipt["screens"])==POINTS,"Prior points and query scope")
    expected={(n,k) for n in range(2) for k in (*TARGETS[sec],*RESIDUALS[sec])}
    by={(x["point"],tuple(x["target"])):x for x in receipt["witnesses"]}
    require(set(by)==expected and len(by)==len(receipt["witnesses"]),"Prior witness inventory")
    for n,pt in enumerate(POINTS):
        t=by[n,TARGETS[sec][0]]
        form=sparse(t["remainder"],pt[0])
        require(not t["candidate_only"],"Outstanding original target")
        if sec==237:
            a,b=RESIDUALS[sec]
            require(set(form)-masters=={a,b} and (form[a]+form[b])%pt[0]==0,"237 antisymmetric residual")
            require(all(not by[n,k]["candidate_only"] and not by[n,k]["weights"] for k in (a,b)),
                    "237 individual residuals")
        else:
            require(form=={TARGETS[sec][0]:1} and not t["weights"],"238 target free")
            require(all(by[n,k]["candidate_only"] and by[n,k]["weights"] and
                        set(sparse(by[n,k]["remainder"],pt[0]))<=masters for k in RESIDUALS[sec]),
                    "234 lower candidate-only")
    for item in receipt["generated_stages"]:
        require(item["sector"]&sec==item["sector"] and receipt["evidence"].get(item["path"])==item["sha256"],
                "Prior generated source provenance")
    return receipt["generated_stages"]


def summarize(base,keys,masters):
    return [dict(point=pt,candidate_only=sum(set(row)<=masters for row in rows),
                 residual_by_sector=Counter(sector(k) for k in set().union(*map(set,rows))-masters),
                 targets=[dict(target=k,remainder=sorted(row.items()),candidate_only=set(row)<=masters)
                          for k,row in zip(keys,rows)])
            for pt,rows in zip(POINTS,base)]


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


def eligible(k,sectors):
    return sector(k) in sectors and sum(max(-v,0) for v in k)<=MAX_DEGREE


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
    p237=root/"vp05_stage5_remaining_237_three_exact_certificate"/CERT237_REPORT
    final237=link.load_pin(p237,CERT237_SHA)
    aname,asha=AUDIT_REPORTS[SEC]
    ap=root/"vp05_stage5_remaining_last_selected_point_audit"/aname
    audit=link.load_pin(ap,asha)
    require(audit["status"]==AUDIT_STATUS and audit["sector"]==SEC and audit["historical_witness_replay"] and
            tuple(tuple(x["point"]) for x in audit["points"][1:])==POINTS and
            all(not x["candidate_relations"] and not x["singular_source_indices"] for x in audit["points"][1:]),"Generic point audit scope")
    priorname,priorsha=PREVIOUS_REPORTS[SEC]
    priorpath=root/"vp05_stage5_remaining_last_two_focused"/priorname
    prior=link.load_pin(priorpath,priorsha)
    pins=dict(finalcert["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Pin conflict");pins[p]=h
    for p,h in final229["evidence"].items():pin(p,h)
    for item in final229["proof_artifacts"]:pin(item["path"],item["sha256"])
    pin(p229,FINAL229_SHA)
    for p,h in final237["evidence"].items():pin(p,h)
    for p,h in audit["evidence"].items():pin(p,h)
    pin(p237,CERT237_SHA);pin(ap,asha)
    pin(priorpath,priorsha)
    for p,h in prior["evidence"].items():pin(p,h)
    for p,h in ((cp,CERT_SHA),(ep,EXT_SHA),(rp,SHA),(dp,COUPLED_SHA),(jp,JOINT_SHA),(tp,TOP_SHA),(fp,FINAL_SHA)):pin(p,h)
    for item in top["sectors"]+joint["blocks"]+diagnostic["generated_stages"]:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    keys=list(TARGETS[SEC])
    require(len(masters)==63 and not set(keys)&masters,"Target scope")
    prior_generated=validate_prior(prior,SEC,masters)
    del prior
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
    finalrules=verify_237_receipt(final237,masters)
    require(not set(added)&set(finalrules),"Distinct 237 rule scope")
    added.update(finalrules)
    residuals=set(RESIDUALS[SEC])
    require(not residuals&masters and all(sector(k)!=SEC and descendant(k,SEC) for k in residuals),"Lower residual scope")
    for point in audit["points"][1:]:
        target=next(x for x in point["targets"] if tuple(x["target"])==keys[0])
        require(not target["candidate_only"],"Outstanding target scope")
        if SEC==237:
            require(set(sparse(target["remainder"],point["point"][0]))-masters==residuals,"237 generic residual scope")
        else:
            require(residuals<=set(map(tuple,audit["baseline_residuals"])),"238 baseline residual scope")
    del finalcert,completed,final229,final237,audit
    FOCUS=set(keys)|residuals
    SYMMETRY_SECTORS={sector(k) for k in FOCUS if descendant(k,SEC)}
    require(all(descendant(k,SEC) for k in FOCUS),"Remaining focus sector scope")
    print("VP05_LAST_TWO_FOCUS",json.dumps(dict(sector=SEC,residuals=sorted(residuals),points=POINTS)),flush=True)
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
    @lru_cache(maxsize=65536)
    def ev(n,c):return mod_value(c,POINTS[n])
    coefficient=lru_cache(maxsize=32768)(parse)
    engines=[Focus(pt,masters,FOCUS) for pt in POINTS]
    refs=[];rows=[[],[]];seen=set();inventory=set(FOCUS);singular=[[],[]];symrecords=[]
    dest=root/"vp05_stage5_remaining_last_two_novel_frontier";dest.mkdir(exist_ok=True)
    code_sha=file_hash(__file__)
    fingerprint=hashlib.sha256(f"{SEC}:{priorsha}:{code_sha}".encode()).hexdigest()
    checkpoint=dest/f"sector{SEC}_{fingerprint}_checkpoint.json"
    generated=[]
    if checkpoint.exists():
        state0=json.loads(checkpoint.read_text(encoding="utf-8"))
        require(state0["fingerprint"]==fingerprint,"Frontier checkpoint fingerprint")
        generated=state0["stages"]
        require(len({x["path"] for x in generated})==len(generated) and
                sum(x["seed_count"] for x in generated)<=MAX_NEW_SEEDS,"Frontier checkpoint bound")
        for item in generated:
            require(Path(item["path"]).resolve().parent==dest.resolve() and item["sector"]==frontier_scope(SEC)[0],
                    "Frontier checkpoint scope")
            pin(item["path"],item["sha256"])
        w.b.r.check_pins(pins)
    def insert(items,ref,mode):
        idx=len(refs);refs.append(dict(index=idx,**ref))
        inventory.update(tuple(k) for k,c in items if eligible(tuple(k),SYMMETRY_SECTORS))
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
        forms=[[e.form({k:1})[0] for k in keys] for e in engines]
        print(label,json.dumps(dict(sector=SEC,rows=len(refs),symmetry_rows=len(symrecords),points=[dict(rank=len(e.piv),
             candidate_only=sum(set(f)<=masters for f in fs),residuals=len(set().union(*map(set,fs))-masters),
             candidate_relations=e.relations) for e,fs in zip(engines,forms)])),flush=True)
        return all(set(f)<=masters for fs in forms for f in fs) and not any(e.relations for e in engines) and not any(singular)
    sym_seen=set()
    def add_sym(k,mi):
        if (k,mi) in sym_seen:return
        sym_seen.add((k,mi))
        t=transforms[mi];require(sector(k)==t["sector"],"Symmetry source sector")
        img,row=symmetry_row(k,t["matched_lines"],t["coords"],Y)
        if not row:return
        ref=dict(kind="self_symmetry",map_index=mi,key=k,transformed=encode(img),row=encode(row))
        symrecords.append(ref);insert(ref["row"],ref,"new")
    # Previously retained full original-sector and lower-sector source witnesses.
    inventories=[(x,"saved","exact_source_records") for x in top["sectors"]+joint["blocks"]]
    inventories += [(x,"new","records") for x in diagnostic["generated_stages"]+prior_generated+generated]
    inventories=[(x,m,f) for x,m,f in inventories if x["sector"]&SEC==x["sector"]]
    inventories.sort(key=lambda t:(t[0]["sector"].bit_count(),t[0]["sector"],t[1]))
    for item,mode,field in inventories:
        data=link.load_pin(Path(item["path"]),item["sha256"])
        if item in generated:
            require(data["fingerprint"]==fingerprint and data["sector"]==item["sector"] and
                    len(data["records"])==item["rows"] and
                    len({tuple(x["seed"]) for x in data["records"]})==item["seed_count"],"Checkpoint source inventory")
        for count,rec in enumerate(data[field],1):
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            require(sector(k)==item["sector"] and descendant(k,SEC),"Source sector scope")
            if count%300==0:w.j.check_host()
            if (k,ij) in seen:continue
            seen.add((k,ij))
            insert(rec["row"] if mode=="saved" else rec["raw"],dict(kind="ibp",seed=k,derivative=ij,
                source_path=item["path"],source_sha256=item["sha256"],source_index=rec["index"],projection=mode),mode)
        state("VP05_LAST_QUOTIENT_REUSE");w.j.check_host()
    # Only if needed, add bounded exact within-sector maps for the actual
    # residual sectors and target sector, with Gram-preserving externals.
    if not state("VP05_LAST_QUOTIENT_INITIAL") and not any(e.relations for e in engines) and not any(singular):
        for sec in sorted(SYMMETRY_SECTORS,key=lambda s:(s==SEC,s.bit_count(),s)):
            scalar=tuple(int(bool(sec&1<<i)) for i in range(12))
            for e in gram_maps(gram):
                for m,lines in maps(scalar,scalar,vectors,masses,e):
                    if sum(t["sector"]==sec for t in transforms)>=MAX_MAPS_PER_SECTOR:break
                    register(sec,e,m,lines)
                if sum(t["sector"]==sec for t in transforms)>=MAX_MAPS_PER_SECTOR:break
        for mi,t in enumerate(transforms):
            keys0=sorted((k for k in inventory if sector(k)==t["sector"]),key=lambda k:(k not in residuals,k not in FOCUS,sum(abs(v) for v in k),k))
            for i,k in enumerate(keys0[:MAX_KEYS_PER_MAP],1):
                add_sym(k,mi)
                if i%100==0:w.j.check_host()
            if state("VP05_LAST_QUOTIENT_SYMMETRY") or any(e.relations for e in engines) or any(singular):break
    # Targeted IBP generation only after reuse and verified self-maps.
    if not state("VP05_LAST_TWO_AFTER_REUSE") and not any(e.relations for e in engines) and not any(singular):
        for sec,focus in [frontier_scope(SEC)]:
            remaining=MAX_NEW_SEEDS-sum(item["seed_count"] for item in generated)
            plan=novel_plan(sec,focus,seen,tuple(sorted(kernel)),remaining)
            print("VP05_NOVEL_SEED_PLAN",json.dumps(dict(sector=SEC,frontier_sector=sec,
                  remaining_budget=remaining,novel_seeds=len(plan),r_max=10,s_max=3 if sec==238 else 7)),flush=True)
            for offset in range(0,len(plan),BATCH_SEEDS):
                fresh=[]
                for k in plan[offset:offset+BATCH_SEEDS]:
                    for ij in sorted(kernel):
                        if (k,ij) in seen:continue
                        original=w.f.p.q.exact_row(k,kernel[ij],*ij)
                        raw={j:F.from_sympy(w.sp.sympify(v)) for j,v in original.items() if v!=0}
                        require(all(descendant(j,sec) for j in raw),"New IBP sector scope")
                        fresh.append(dict(index=len(fresh),seed=k,derivative=ij,raw=encode(raw)))
                    w.j.check_host()
                if not fresh:continue
                path=dest/f"sector{SEC}_frontier{sec}_sources_{time.time_ns()}.json"
                w.j.cov.save_report(path,dict(sector=sec,fingerprint=fingerprint,code_sha256=code_sha,records=fresh))
                sha=file_hash(path);pin(path,sha)
                generated.append(dict(sector=sec,path=str(path),sha256=sha,rows=len(fresh),
                                      seed_count=len({tuple(rec["seed"]) for rec in fresh})))
                tmp=checkpoint.with_suffix(".tmp")
                tmp.write_text(json.dumps(dict(fingerprint=fingerprint,stages=generated)),encoding="utf-8")
                os.replace(tmp,checkpoint)
                for rec in fresh:
                    k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
                    seen.add((k,ij))
                    insert(rec["raw"],dict(kind="ibp",seed=k,derivative=ij,source_path=str(path),
                        source_sha256=sha,source_index=rec["index"],projection="new"),"new")
                for mi,t in enumerate(transforms):
                    if t["sector"]!=sec:continue
                    nearby=sorted((k for k in inventory if sector(k)==sec and (k,mi) not in sym_seen),
                        key=lambda k:(min(sum(abs(x-y) for x,y in zip(k,j)) for j in focus),sum(abs(v) for v in k),k))
                    for k in nearby[:64]:add_sym(k,mi)
                w.j.check_host()
                if state("VP05_NOVEL_FRONTIER_BATCH") or any(e.relations for e in engines) or any(singular):break
            else:continue
            break
    state("VP05_LAST_TWO_FINAL")
    witnesses=[];used=set();target_forms=[];linear_witnesses=[]
    for n,e in enumerate(engines):
        forms=[]
        for k in keys+sorted(residuals):
            form,weights=e.form({k:1},True);check={k:1}
            for i,c in weights.items():axpy(check,rows[n][i],-c,e.p)
            require(check==form,"Target witness replay")
            used.update(weights)
            if k in keys:forms.append(form)
            witnesses.append(dict(point=n,target=k,weights=sorted(weights.items()),remainder=sorted(form.items()),candidate_only=set(form)<=masters))
        if SEC==237:
            a,b=RESIDUALS[SEC];query={a:1,b:e.p-1}
            form,weights=e.form(query,True);check=dict(query)
            for i,c in weights.items():axpy(check,rows[n][i],-c,e.p)
            require(check==form,"Antisymmetric witness replay")
            used.update(weights)
            linear_witnesses.append(dict(point=n,expression=sorted(query.items()),weights=sorted(weights.items()),
                                         remainder=sorted(form.items()),candidate_only=set(form)<=masters))
        target_forms.append(forms)
        w.j.check_host()
    relation_witnesses=[]
    for n,e in enumerate(engines):
        for rec in e.relation_examples:
            weights=e.expand({i:(-c)%e.p for i,c in rec["deps"]});weights[rec["index"]]=1
            row={}
            for i,c in weights.items():axpy(row,rows[n][i],c,e.p)
            require(row==dict(rec["row"]) and set(row)<=masters,"Candidate relation replay")
            used.update(weights);relation_witnesses.append(dict(point=n,row=rec["row"],weights=sorted(weights.items())))
    screens=summarize(target_forms,keys,masters)
    both=sum(all(set(fs[i])<=masters for fs in target_forms) for i in range(len(keys)))
    w.b.r.check_pins(pins);w.j.check_host()
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,sector=SEC,targets=keys,baseline_residuals=sorted(residuals),
        transforms=[{k:v for k,v in t.items() if k!="coords"} for t in transforms],source_count=len(refs),symmetry_count=len(symrecords),
        sources=[refs[i] for i in sorted(used)],witnesses=witnesses,screens=screens,both_candidate_only=both,generated_stages=generated,
        linear_witnesses=linear_witnesses,previous_report=str(priorpath),previous_sha256=priorsha,
        fingerprint=fingerprint,novel_seed_count=sum(x["seed_count"] for x in generated),
        candidate_relation_examples=relation_witnesses,clean_generic_screen=both==len(keys) and not any(e.relations for e in engines) and not any(singular),
        candidate_relations=[e.relations for e in engines],singular_source_indices=singular,evidence=pins,code_sha256=file_hash(__file__),
        production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(sector=SEC,rows=len(refs),symmetry_rows=len(symrecords),both_candidate_only=both,
        candidate_relations=[e.relations for e in engines],singular=[len(s) for s in singular],points=[{k:v for k,v in s.items() if k!="targets"} for s in screens],path=str(result))),flush=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--sector",type=int,choices=tuple(TARGETS))
    args=parser.parse_args()
    for sec in (args.sector,) if args.sector else TARGETS:run(sec)


