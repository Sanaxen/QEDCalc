"""Final VP05 237 upper certificate, composing the already exact A-B relation.

Historical upper projection is reconstructed from canonical raw IBPs.
Keep A,B as protected temporary columns; prove their opposite coefficients
over Q(d,z), then compose the pinned exact lower certificate.
"""
from examples.three_loop_stage5_vp05_remaining_cut_joint_reopt import *
from examples import three_loop_stage5_vp05_remaining_cut_joint_reopt as jointmod
from examples import three_loop_stage5_vp05_remaining_factorized_leaf as leaf

from examples import three_loop_stage5_vp05_remaining_generic_exact_blocks as previous
STATUS="VP05_REMAINING_FINAL_UPPER_COMPOSED_EXACT_CERTIFICATE_NOT_RETENTION"
PREVIOUS_CODE="58194e0c87205411e05b44b3105b3457e29565c7a90d2d903c98502a790f0f0e"
SOLVER_CODE="b83e00b9a2992e45e21b59914d0c8736fdc4f202e5661cdf5c2a7352309f0a47"
EXACT_REPORTS={
    238:("report_1798529265409300700.json","22d71cd6bd474f85b903638a5c87deb827ecf86d9cf63b63c9b051bd8b24ceef"),
    237:("report_1798531030401395500.json","507e3fad6e262bcfd139f7663b19d7ffce4578f0d112df651f01a9dd760d4761"),
}
from examples import three_loop_stage5_vp05_remaining_shared_lower_completion as shared
from examples import three_loop_stage5_vp05_remaining_exact_blocks as block
from examples.three_loop_stage5_vp05_remaining_206_exact_certificate import native_axpy,neg
SHARED_NAME="report_1798527160241127200.json"
SHARED_SHA="812d007553c68ea3746708e92914f5f89ae74e614777b8c45e3975a4239abf54"
SHARED_CODE="2d03c6d9e8d6cdb277a0a6483b10e3fdca92aee26372c53ab681e521d155afc4"
JOINT_CODE="577167416f1e0657613d1f7d6f3ebac05bf33c76818f7979b203f9484594ad47"
JOINT_REPORTS={
    237:("report_1798525171223260200.json","a60850fc1d97a5a51d03d9fa7da1254cbb1d7f0382e7d9651831b291f9289e2c"),
    238:("report_1798524273621721200.json","04ed84f4147ed21476098b99f84f870d96b32c646d992aeddd9a03f24cf570d6"),
}
LEAF_SECTORS={142,172,198,225,232}
BUDGET={237:480,238:160}
BATCH=40

def validate_exact(r,sec,masters=None,expected=None):
    """Hash-pinned proof receipt gate; do not reparse enormous weight polynomials."""
    a,b=RESIDUALS[237]
    query={a:F.one,b:-F.one} if sec==237 else {TARGETS[238][0]:F.one}
    count,support,terms,blocks={237:(10378,10304,12,128),238:(7525,6218,19,208)}[sec]
    require(r["status"]==previous.STATUS and r["top"]==sec and not r["upper"]
        and r["code_sha256"]==PREVIOUS_CODE and r["solver_sha256"]==SOLVER_CODE
        and decode(r["query"])==query and r["certificate_complete"] and r["source_replay_verified"]
        and r["independent_exact_combination_verified"] and r["candidate_only"] and r["samples"]==[True,True]
        and tuple(tuple(x) for x in r["sample_points"])==POINTS and r["sampled_candidate_relations"]==[0,0]
        and r["conditional_on_pinned_substitutions"] and not any(r[k] for k in ("production_inserted","promotion_ready","full_closure_proven")),
        "Exact lower receipt")
    require(r["source_count"]==count and r["support"]==support and len(r["sources"])==support
        and len(r["block_sizes"])==blocks and sum(r["block_sizes"])==support and all(x>0 for x in r["block_sizes"]),"Exact lower source scope")
    source_ids={x["index"] for x in r["sources"]}
    require(len(source_ids)==support and all(0<=i<count for i in source_ids),"Exact lower indices")
    require(len(r["weights"])==support and {tuple(x[0]) for x in r["weights"]}=={(i,) for i in source_ids}
        and all(isinstance(c,str) and c not in ("","0") for k,c in r["weights"]),"Exact lower weights")
    for item in r["sources"]:
        ref=item["reference"]
        if ref["kind"]=="raw_ibp":require(r["evidence"].get(ref["source_path"])==ref["source_sha256"],"Exact lower raw pin")
    rule=decode(r["exact_rule"]);require(len(rule)==terms,"Exact lower rule terms")
    if masters is not None:require(set(rule)<=masters,"Exact lower candidate support")
    if expected is not None:
        for pt,want in zip(POINTS,expected):
            require({k:v for k,c in rule.items() if (v:=mod_value(c,pt))}==want,"Exact lower sample replay")
    return rule

def compose_upper(row,difference,masters):
    """Require a true coefficient identity, not equality merely at sample points."""
    a,b=RESIDUALS[237]
    require(set(difference)<=masters and not {a,b}&masters and set(row)<=masters|{a,b},"Upper remainder scope")
    ca=row.get(a,F.zero);cb=row.get(b,F.zero)
    require(ca+cb==F.zero,"Generic opposite coefficient identity not proven")
    out={k:v for k,v in row.items() if k in masters}
    for k,v in difference.items():
        q=out.get(k,F.zero)+ca*v
        if q:out[k]=q
        else:out.pop(k,None)
    return out,ca

def run():
    SEC=237;upper=True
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
    for path,h in ((root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA),
                   (root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)):
        pin(path,h)
    del finalcert,completed,final229,final237,audit
    name,sha=CUT_REPORTS[SEC]
    cp0=root/"vp05_stage5_remaining_cut_diagnostic"/name
    cutreceipt=link.load_pin(cp0,sha);pin(cp0,sha)
    sec,query0=validate_cut(cutreceipt,SEC,masters)
    for path,h in cutreceipt["evidence"].items():pin(path,h)
    pnew=root/"vp05_stage5_remaining_last_two_novel_frontier"/cutmod.REPORTS[SEC][0]
    frontier=link.load_pin(pnew,cutmod.REPORTS[SEC][1]);pin(pnew,cutmod.REPORTS[SEC][1])
    cutmod.verify_receipt(frontier,SEC)
    for path,h in frontier["evidence"].items():pin(path,h)
    pin(link.MANIFEST,link.MANIFEST_SHA)
    w.b.r.check_pins(pins)
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    mom=[identity.f.a.momentum(x) for x in props];masses=[x.mass for x in props]
    vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(x) for x in identity.old.MOM]) for v in mom]
    gram=sp.Matrix([[identity.old.dot(i,j) for j in (3,4)] for i in (3,4)])
    X=list(identity.old.X);Y=sp.symbols("Y0:12")
    polys=[identity.polynomial(v,m) for v,m in zip(mom,masses)]
    A=sp.Matrix(polys).jacobian(X);require(A.shape==(12,12) and A.det()!=0,"Coordinate basis")
    xmap=dict(zip(X,A.inv()*(sp.Matrix(Y)-(sp.Matrix(polys)-A*sp.Matrix(X)))))
    dynamic=geometry(props,jr)
    require(ext=={tuple(k):decode(v) for k,v in external["rules"]} and
            all(set(v)<=masters for v in [*extra.values(),*ext.values(),*added.values()]),"Exact substitution scope")

    @lru_cache(maxsize=32)
    def coordinates(mapping_index,which):
        t=(cutreceipt if which=="cut" else frontier)["transforms"][mapping_index]
        E=tuple(map(tuple,t["external"]));mapping=tuple(tuple(Fraction(c) for c in v) for v in t["mapping"])
        scalar=tuple(int(bool(t["sector"]&1<<i)) for i in range(12));matched=t["matched_lines"]
        check_map(scalar,scalar,vectors,masses,gram,E,mapping,matched)
        T=sp.Matrix(mapping).col_join(sp.zeros(2,3).row_join(sp.Matrix(E)))
        sub={k:sum(T[i,j]*v for j,v in enumerate(identity.old.MOM)) for i,k in enumerate(identity.old.MOM)}
        coords=tuple(sp.expand(identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m).subs(xmap,simultaneous=True)) for v,m in zip(mom,masses))
        require([str(c) for c in coords]==t["coordinate_polynomials"],"Symmetry coordinates")
        return t,coords

    def symmetry(ref,which):
        t,coords=coordinates(ref["map_index"],which);k=tuple(ref["key"])
        require(sector(k)==t["sector"],"Symmetry sector")
        img,row=symmetry_row(k,t["matched_lines"],coords,Y)
        require(img==decode(ref["transformed"]) and row==decode(ref["row"]),"Full symmetry replay")
        return row

    @lru_cache(maxsize=2)
    def inventory(path,sha,field):
        data=link.load_pin(Path(path),sha)
        result={rec["index"]:rec for rec in data[field]}
        require(len(result)==len(data[field]),"Raw index uniqueness")
        return result

    def cut_raw(ref):
        if ref["kind"]=="self_symmetry":return symmetry(ref,"cut")
        require(ref["kind"]=="raw_ibp","Selected cut source kind")
        index=inventory(ref["source_path"],ref["source_sha256"],ref["source_field"])
        rec=index[ref["source_index"]]
        require(rec["seed"]==ref["seed"] and rec["derivative"]==ref["derivative"],"Cut source reference")
        return decode(rec["raw"])

    bname,bsha=BRIDGE_REPORTS[SEC]
    bp=root/"vp05_stage5_remaining_cut_lower_bridge"/bname
    bridge=link.load_pin(bp,bsha);pin(bp,bsha)
    validate_bridge(bridge,SEC,cutreceipt,masters)
    for path,h in bridge["evidence"].items():pin(path,h)
    w.b.r.check_pins(pins)
    @lru_cache(maxsize=65536)
    def normal(k):
        if k in masters:return {k:F.one}
        if k in known:row=known[k]
        else:
            tag,row=dynamic(k)
            if row is None:row={k:F.one}
        return substitute(row,extra,eq,ext,added)

    require(file_hash(previous.__file__)==PREVIOUS_CODE and file_hash(block.__file__)==SOLVER_CODE,"Prior exact implementation pins")
    lname,lsha=shared.RECEIPTS[237]
    lp=root/"vp05_stage5_remaining_factorized_leaf_bridge"/lname
    lr=link.load_pin(lp,lsha);pin(lp,lsha);shared.validate_leaf(lr,237,masters)
    for p,h in lr["evidence"].items():pin(p,h)
    spath=root/"vp05_stage5_remaining_shared_lower_completion"/SHARED_NAME
    screen238=link.load_pin(spath,SHARED_SHA);pin(spath,SHARED_SHA);previous.validate_shared(screen238,masters)
    for p,h in screen238["evidence"].items():pin(p,h)
    diff=None
    for sec,(name,sha) in EXACT_REPORTS.items():
        path=root/"vp05_stage5_remaining_generic_exact_blocks"/name
        receipt=link.load_pin(path,sha);pin(path,sha)
        expect=[sparse(x["remainder"],pt[0]) for x,pt in zip((lr if sec==237 else screen238)["witnesses"],POINTS)]
        rule=validate_exact(receipt,sec,masters,expect)
        for p,h in receipt["evidence"].items():pin(p,h)
        if sec==237:diff=rule
        del receipt
    require(diff is not None,"Pinned exact difference")
    w.b.r.check_pins(pins)
    target=TARGETS[237][0];a,b=RESIDUALS[237]
    temporary=masters|{a,b}
    query0={target:1};query={target:F.one}
    upper_witnesses=[next(x for x in frontier["witnesses"] if x["point"]==n and tuple(x["target"])==target) for n in range(2)]
    expected=[sparse(x["remainder"],pt[0]) for x,pt in zip(upper_witnesses,POINTS)]
    expected_final=[sparse(x["original_target_remainder"],pt[0]) for x,pt in zip(lr["witnesses"],POINTS)]
    for pt,up,want in zip(POINTS,expected,expected_final):
        require(set(up)-masters=={a,b} and (up[a]+up[b])%pt[0]==0,"Pinned upper difference")
        form={k:v for k,v in up.items() if k in masters}
        axpy(form,{k:v for k,c in diff.items() if (v:=mod_value(c,pt))},up[a],pt[0])
        require(form==want,"Pinned modular composition")
    source_ids=set().union(*(set(dict(x["weights"])) for x in upper_witnesses))
    upper_refs=[x for x in frontier["sources"] if x["index"] in source_ids]
    require(len(upper_refs)==len(source_ids) and len(upper_refs)>0,"Upper source witness scope")
    @lru_cache(maxsize=65536)
    def saved_normal(sec,k):
        if k in known:return known[k]
        if sector(k)==sec:return {k:F.one}
        tag,r=dynamic(k);return {k:F.one} if r is None else r
    @lru_cache(maxsize=65536)
    def historical_saved_normal(k):
        return substitute(known.get(k,{k:F.one}),extra,eq,ext,added)
    def regenerate(kind,ref):
        require(kind=="upper","Only selected upper sources")
        if ref["kind"]=="self_symmetry":return project(symmetry(ref,"frontier"),normal)
        require(ref["kind"]=="ibp" and ref["projection"] in ("saved","new"),"Upper source kind")
        field="exact_source_records" if ref["projection"]=="saved" else "records"
        rec=inventory(ref["source_path"],ref["source_sha256"],field)[ref["source_index"]]
        require(rec["seed"]==ref["seed"] and rec["derivative"]==ref["derivative"],"Upper source reference")
        raw=decode(rec["raw"]);k,ij=tuple(ref["seed"]),tuple(ref["derivative"])
        original=w.f.p.q.exact_row(k,kernel[ij],*ij)
        actual={j:F.from_sympy(w.sp.sympify(v)) for j,v in original.items() if v!=0}
        require(actual==raw,"Upper raw IBP regeneration")
        if ref["projection"]=="saved":
            saved=project(raw,lambda j:saved_normal(sector(k),j))
            require(saved==decode(rec["row"]),"Historical saved exact projection")
            return project(saved,historical_saved_normal)
        return project(raw,normal)
    refs=[];rows=[];seen=set()
    groups=[("upper",upper_refs)]
    dest=root/"vp05_stage5_remaining_final_upper_exact";dest.mkdir(exist_ok=True)
    prep_fp=hashlib.sha256(json.dumps([SEC,upper,file_hash(__file__),sorted(pins.items())],sort_keys=True).encode()).hexdigest()
    prep_index=dest/f"sector{SEC}_{int(upper)}_{prep_fp}_sources.json"
    prep={}
    if prep_index.exists():
        st=json.loads(prep_index.read_text(encoding="utf-8"));require(st["fingerprint"]==prep_fp,"Source cache fingerprint")
        prep=st["chunks"]
    for kind,group in groups:
        for start in range(0,len(group),250):
            selected=[]
            for ref in group[start:start+250]:
                if ref["kind"] in ("raw_ibp","ibp"):
                    key=(tuple(ref["seed"]),tuple(ref["derivative"]))
                    if key in seen:continue
                    seen.add(key)
                selected.append(ref)
            chunk_id=f"{kind}:{start}"
            if chunk_id in prep:
                item=prep[chunk_id];path=Path(item["path"])
                require(path.resolve().parent==dest.resolve(),"Source cache path")
                payload=link.load_pin(path,item["sha256"])
                require(payload["fingerprint"]==prep_fp and payload["chunk"]==chunk_id
                    and payload["references"]==selected and len(payload["rows"])==len(selected),"Source cache scope")
                output=[decode(r) for r in payload["rows"]]
            else:
                output=[regenerate(kind,ref) for ref in selected]
                path=dest/f"sector{SEC}_{int(upper)}_{prep_fp}_{kind}_{start}.json"
                tmp=path.with_suffix(".tmp")
                tmp.write_text(json.dumps(dict(fingerprint=prep_fp,chunk=chunk_id,references=selected,rows=[encode(r) for r in output])),encoding="utf-8")
                os.replace(tmp,path)
                prep[chunk_id]=dict(path=str(path),sha256=file_hash(path))
                tmp=prep_index.with_suffix(".tmp");tmp.write_text(json.dumps(dict(fingerprint=prep_fp,chunks=prep)),encoding="utf-8");os.replace(tmp,prep_index)
            for ref,r in zip(selected,output):
                if r:refs.append((kind,ref));rows.append(r)
            print("VP05_FINAL_EXACT_SOURCE",SEC,upper,kind,min(start+250,len(group)),len(group),len(rows),flush=True);w.j.check_host()
    # Choose the independent exact row subset using the modular screening only.
    ev0=lru_cache(maxsize=65536)(mod_value)
    def evaluate(r,pt):return {k:v for k,c in r.items() if (v:=ev0(c,pt))}
    engines=[]
    for pt,want in zip(POINTS,expected):
        e=Coupled(pt,temporary,set())
        for i,r in enumerate(rows):
            e.insert(evaluate(r,pt),i)
            if i%300==0:w.j.check_host()
        f,weights=e.form(evaluate(query,pt),True)
        require(f==want and not e.relations,"Combined generic screen differs")
        engines.append(weights)
    # First point support is a sufficient candidate subsystem. Select pivot
    # columns from its independent rows; exact replay on ALL columns is mandatory.
    ids=sorted(engines[0]);pt=POINTS[0];e=Coupled(pt,temporary,set())
    for i in ids:e.insert(evaluate(rows[i],pt),i)
    keys=sorted(e.piv);require(len(keys)==len(ids) and not e.relations,"Square subsystem rank")
    equations=[{} for _ in keys];ki={k:i for i,k in enumerate(keys)}
    for i in ids:
        for k,c in rows[i].items():
            if k in ki:equations[ki[k]][i]=c
    match=block.matching(equations);comps=block.blocks(equations,match)
    print("VP05_FINAL_EXACT_BLOCK_PLAN",json.dumps(dict(top=SEC,upper=upper,rows=len(rows),selected=len(ids),
        blocks=len(comps),largest=sorted(map(len,comps),reverse=True)[:20])),flush=True)
    # Every accepted exact weight is replayed over the full generic rows.
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native
    from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as arithmetic
    a=arithmetic.install(native.native_preflight())
    zero=(a.one-a.one,a.one)
    eqby={match[i]:i for i in match}
    fp=hashlib.sha256(json.dumps([SEC,upper,file_hash(__file__),file_hash(block.__file__),sorted(pins.items()),ids,keys,comps],sort_keys=True).encode()).hexdigest()
    cp=dest/f"sector{SEC}_{int(upper)}_{fp}_checkpoint.json"
    weights={};done=0;parts=[]
    if cp.exists():
        st=json.loads(cp.read_text(encoding="utf-8"));require(st["fingerprint"]==fp,"Exact checkpoint id")
        done=st["done"];require(0<=done<=len(comps),"Checkpoint prefix")
        parts=st["parts"];end=0
        for item in parts:
            path=Path(item["path"]);require(path.resolve().parent==dest.resolve(),"Block cache path")
            payload=link.load_pin(path,item["sha256"])
            require(payload["fingerprint"]==fp and payload["start"]==end and end<payload["end"]<=done,"Block cache prefix")
            completed={v for comp in comps[end:payload["end"]] for v in comp}
            saved={k[0]:a.native(v) for k,v in decode(payload["weights"]).items()}
            require(set(saved)<=completed and not completed&set(weights),"Checkpoint variables")
            weights.update({v:saved.get(v,zero) for v in completed});end=payload["end"]
        require(end==done,"Block cache completeness")
    committed=done
    def system(comp):
        local_keys=set(comp);eqs=[];rhs=[]
        for v in comp:
            i=eqby[v];r=equations[i];q=a.native(query[keys[i]]) if keys[i] in query else zero
            local={}
            for j,c in r.items():
                c=a.native(c)
                if j in local_keys:local[j]=c
                else:q=a.add(q,neg(a.multiply(c,weights[j])))
            eqs.append(local);rhs.append(q)
        return eqs,rhs
    def verify(comp,eqs,rhs):
        for r,q in zip(eqs,rhs):
            for j,c in r.items():q=a.add(q,neg(a.multiply(c,weights[j])))
            require(not q[0],"Exact block equation replay")
    for comp in comps[:done]:
        eqs,rhs=system(comp);verify(comp,eqs,rhs)
    for n in range(done,len(comps)):
        comp=comps[n];eqs,rhs=system(comp)
        weights.update(block.solve_block(a,eqs,rhs,lambda i:(w.j.check_host(),print("VP05_FINAL_EXACT_BLOCK_PROGRESS",SEC,upper,n,len(comp),i,flush=True))))
        verify(comp,eqs,rhs)
        if (n+1)%50==0 or len(comp)>20 or n+1==len(comps):
            part=dest/f"sector{SEC}_{int(upper)}_{fp}_blocks_{committed}_{n+1}.json"
            variables={v for group in comps[committed:n+1] for v in group}
            tmp=part.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(fingerprint=fp,start=committed,end=n+1,
                weights=native.canonical_row(a,{(i,):weights[i] for i in variables if weights[i][0]}))),encoding="utf-8")
            os.replace(tmp,part)
            parts.append(dict(path=str(part),sha256=file_hash(part)))
            tmp=cp.with_suffix(".tmp");tmp.write_text(json.dumps(dict(fingerprint=fp,done=n+1,parts=parts)),encoding="utf-8")
            os.replace(tmp,cp);committed=n+1;w.j.check_host()
            print("VP05_FINAL_EXACT_BLOCK_CHECKPOINT",SEC,upper,n+1,len(comps),len(weights),flush=True)
    check={k:a.native(v) for k,v in query.items()}
    for count,(i,c) in enumerate(sorted(weights.items()),1):
        if not c[0]:continue
        kind,ref=refs[i];r=regenerate(kind,ref)
        require(r==rows[i],"Independent full source replay")
        native_axpy(a,check,{k:a.native(v) for k,v in r.items()},neg(c))
        if count%100==0:w.j.check_host()
    upper_exact=decode(native.canonical_row(a,check))
    upper_samples=[evaluate(upper_exact,pt)==want for pt,want in zip(POINTS,expected)]
    # Fail closed if the generic upper coefficients are not exactly opposite.
    composition_error=None
    try:
        exact,multiplier=compose_upper(upper_exact,diff,masters)
    except RuntimeError as exc:
        exact=None;multiplier=None;composition_error=str(exc)
    samples=[evaluate(exact,pt)==want for pt,want in zip(POINTS,expected_final)] if exact is not None else [False,False]
    complete=exact is not None and set(exact)<=masters and all(samples) and all(upper_samples)
    w.b.r.check_pins(pins)
    path=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(path,dict(status=STATUS,top=SEC,upper=upper,query=encode({k:F(v) for k,v in query0.items()}),
        exact_rule=encode(exact) if exact is not None else None,upper_exact_remainder=encode(upper_exact),upper_samples=upper_samples,
        composition_error=composition_error,difference_multiplier=str(F.to_sympy(multiplier)) if multiplier is not None else None,
        difference_receipt_sha256=EXACT_REPORTS[237][1],
        sector238_receipt_sha256=EXACT_REPORTS[238][1],exact_opposite_coefficients_verified=composition_error is None,
        source_replay_verified=True,independent_exact_combination_verified=complete,
        certificate_complete=complete,samples=samples,sample_points=POINTS,candidate_only=exact is not None and set(exact)<=masters,
        sampled_candidate_relations=[0,0],
        source_count=len(rows),support=sum(bool(c[0]) for c in weights.values()),sources=[dict(index=i,kind=refs[i][0],reference=refs[i][1]) for i in ids],
        weights=native.canonical_row(a,{(i,):c for i,c in weights.items() if c[0]}),block_sizes=list(map(len,comps)),
        code_sha256=file_hash(__file__),solver_sha256=file_hash(block.__file__),evidence=pins,
        conditional_on_pinned_substitutions=True,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,SEC,upper,complete,str(path),flush=True)
    require(complete,"Generic certificate did not close")
    return path

if __name__=="__main__":run()
