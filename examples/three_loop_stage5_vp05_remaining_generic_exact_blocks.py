"""Generic exact certificate for last VP05 targets via sparse transposed blocks."""
from examples.three_loop_stage5_vp05_remaining_cut_joint_reopt import *
from examples import three_loop_stage5_vp05_remaining_cut_joint_reopt as jointmod
from examples import three_loop_stage5_vp05_remaining_factorized_leaf as leaf

STATUS="VP05_REMAINING_GENERIC_EXACT_BLOCK_CERTIFICATE_NOT_RETENTION"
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

def validate_joint(r,top,masters=None):
    require(r["status"]==jointmod.STATUS and r["top"]==top and r["code_sha256"]==JOINT_CODE
        and r["bridge_sha256"]==BRIDGE_REPORTS[top][1] and r["cut_sha256"]==CUT_REPORTS[top][1]
        and r["bridge_replay_verified"] and r["conditional_prior_upper_form"]==(top==237)
        and r["candidate_relations"]==[0,0] and not r["clean_generic_screen"]
        and r["new_ibp_seeds"]==0 and not any(r[k] for k in ("production_inserted","full_closure_proven","promotion_ready")),
        "Joint receipt")
    require(tuple(tuple(x["point"]) for x in r["witnesses"])==POINTS,"Joint points")
    refs={x["index"]:x for x in r["sources"]}
    require(len(refs)==len(r["sources"]) and all(0<=i<r["source_count"] for i in refs),"Joint sources")
    used=set()
    for pt,w in zip(POINTS,r["witnesses"]):
        p=pt[0];weights=dict(w["weights"])
        require(w["full_projected_source_replay"] and not w["candidate_only"] and
            len(weights)==len(w["weights"]) and all(i in refs and 0<c<p for i,c in weights.items()),"Joint witness")
        used.update(weights)
        if masters is not None:require(len(set(sparse(w["original_target_remainder"],p))-masters)=={237:106,238:61}[top],"Joint free scope")
    require(used==set(refs),"Joint used sources")
    return refs

def analytic_project(row,n,masters):
    out={};pt=POINTS[n]
    for k,c in row.items():
        r=leaf.reduce(k) if sector(k) in LEAF_SECTORS else None
        if k in masters or r is None:r={k:F.one}
        else:
            require(set(r)<=masters,"Analytic candidate destinations")
            r={j:F.from_sympy(v) for j,v in r.items()}
        axpy(out,{j:mod_value(v,pt) for j,v in r.items()},c,pt[0])
    return out

def run(SEC,upper=False):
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

    @lru_cache(maxsize=65536)
    def ev(n,c):return mod_value(c,POINTS[n])

    @lru_cache(maxsize=65536)
    def modular_rule(n,k):
        return {j:v for j,b in normal(k).items() if (v:=ev(n,b))}

    def project_mod(row,n):
        out={}
        for k,c in row.items():axpy(out,modular_rule(n,k),c,POINTS[n][0])
        return out

    # Use the actual canonical host family, not merely the local graph tuple.
    require(leaf.M73 in masters and leaf.M78 in masters,"Analytic scalar candidates")
    LV,LM=leaf.canonical_vectors()
    require(LV==sp.Matrix(vectors) and LM==tuple(int(m=="m2") for m in masses),"Analytic canonical family")
    # Independently regenerate and check scalar IBP equations in each
    # relevant factorized sector over Q(d,z), not just at sample points.
    for s in sorted(LEAF_SECTORS|{73,78}):
        k=tuple(int(bool(s&(1<<i))) for i in range(12))
        require(all(leaf.verify_ibp(k,ij) for ij in sorted(kernel)),"Analytic scalar IBP regression")
        w.j.check_host()
    jname,jsha=JOINT_REPORTS[SEC]
    jp0=root/"vp05_stage5_remaining_cut_joint_reopt"/jname
    jointreceipt=link.load_pin(jp0,jsha);pin(jp0,jsha)
    validate_joint(jointreceipt,SEC,masters)
    for p,h in jointreceipt["evidence"].items():pin(p,h)
    w.b.r.check_pins(pins)
    @lru_cache(maxsize=64)
    def coord_lower(i):
        t=jointreceipt["transforms"][i]
        src=tuple(int(bool(t["src_sector"]&(1<<j))) for j in range(12))
        dst=tuple(int(bool(t["dst_sector"]&(1<<j))) for j in range(12))
        E=tuple(map(tuple,t["external"]));mapping=tuple(tuple(Fraction(c) for c in r) for r in t["mapping"])
        check_map(src,dst,vectors,masses,gram,E,mapping,t["matched_lines"])
        T=sp.Matrix(mapping).col_join(sp.zeros(2,3).row_join(sp.Matrix(E)))
        sub={k:sum(T[i,j]*v for j,v in enumerate(identity.old.MOM)) for i,k in enumerate(identity.old.MOM)}
        coords=tuple(sp.expand(identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m).subs(xmap,simultaneous=True)) for v,m in zip(mom,masses))
        require([str(c) for c in coords]==t["coordinate_polynomials"],"Joint affine coordinates")
        return t,coords
    fs={r["index"]:r for r in frontier["sources"]}
    def raw_ref(ref):
        kind=ref["kind"]
        if kind=="raw_ibp":return cut_raw(ref)
        if kind=="prior_symmetry":
            require(ref["prior_sha256"]==cutmod.REPORTS[SEC][1],"Prior symmetry pin")
            return symmetry(fs[ref["prior_index"]],"frontier")
        if kind=="cut_symmetry":return symmetry(ref,"cut")
        require(kind=="lower_affine","Joint source kind")
        t,coords=coord_lower(ref["map_index"]);k=tuple(ref["key"])
        require(sector(k)==t["src_sector"],"Joint affine sector")
        img,row=symmetry_row(k,t["matched_lines"],coords,Y)
        require(img==decode(ref["transformed"]) and row==decode(ref["row"]),"Joint affine raw replay")
        return row
    # Reconstruct exact equations, not the sampled prior remainder.
    require(file_hash(leaf.__file__)==shared.ANALYTIC_CODE and file_hash(shared.__file__)==SHARED_CODE,"Pinned analytic/shared implementation")
    lname,lsha=shared.RECEIPTS[SEC]
    lp=root/"vp05_stage5_remaining_factorized_leaf_bridge"/lname
    lr=link.load_pin(lp,lsha);pin(lp,lsha);shared.validate_leaf(lr,SEC,masters)
    for p,h in lr["evidence"].items():pin(p,h)
    final=lr
    if SEC==238:
        spath=root/"vp05_stage5_remaining_shared_lower_completion"/SHARED_NAME
        final=link.load_pin(spath,SHARED_SHA);pin(spath,SHARED_SHA)
        validate_shared(final,masters)
        require(all(sparse(x["input_lower_remainder"],pt[0])==sparse(y["remainder"],pt[0])
                    for x,y,pt in zip(final["witnesses"],lr["witnesses"],POINTS)),"Shared input lower form")
        for p,h in final["evidence"].items():pin(p,h)
    w.b.r.check_pins(pins)
    @lru_cache(maxsize=65536)
    def exact_normal(k):
        out={}
        for j,c in normal(k).items():
            r=leaf.reduce(j) if j not in masters and sector(j) in LEAF_SECTORS else None
            if r is None:r={j:F.one}
            else:
                require(set(r)<=masters,"Exact analytic destinations")
                r={h:F.from_sympy(v) for h,v in r.items()}
            for h,v in r.items():
                q=out.get(h,F.zero)+c*v
                if q:out[h]=q
                else:out.pop(h,None)
        return out
    def regenerate(kind,ref):
        if kind=="upper":
            if ref["kind"]=="self_symmetry":return symmetry(ref,"frontier")
            require(ref["kind"]=="ibp","Upper source kind")
            field="exact_source_records" if ref["projection"]=="saved" else "records"
            rec=inventory(ref["source_path"],ref["source_sha256"],field)[ref["source_index"]]
            require(rec["seed"]==ref["seed"] and rec["derivative"]==ref["derivative"],"Upper source reference")
            raw=decode(rec["raw"])
        else:raw=raw_ref(ref) if kind=="joint" else cut_raw(ref)
        if ref["kind"] in ("raw_ibp","ibp"):
            k,ij=tuple(ref["seed"]),tuple(ref["derivative"])
            original=w.f.p.q.exact_row(k,kernel[ij],*ij)
            actual={j:F.from_sympy(w.sp.sympify(v)) for j,v in original.items() if v!=0}
            require(actual==raw,"Generic raw IBP regeneration")
        return raw
    refs=[];rows=[];seen=set()
    groups=[("joint",jointreceipt["sources"]),("leaf",lr["sources"])]
    if SEC==238:groups.append(("shared",final["sources"]))
    if upper:
        require(SEC==237,"Upper scope")
        groups.append(("upper",frontier["sources"]))
        query0={TARGETS[SEC][0]:1}
    query=project({k:F(v) for k,v in query0.items()},exact_normal)
    expected=[sparse(x["original_target_remainder" if SEC==238 or upper else "remainder"],pt[0])
              for x,pt in zip(final["witnesses"],POINTS)]
    dest=root/"vp05_stage5_remaining_generic_exact_blocks";dest.mkdir(exist_ok=True)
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
                output=[project(regenerate(kind,ref),exact_normal) for ref in selected]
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
        e=Coupled(pt,masters,set())
        for i,r in enumerate(rows):
            e.insert(evaluate(r,pt),i)
            if i%300==0:w.j.check_host()
        f,weights=e.form(evaluate(query,pt),True)
        require(f==want and not e.relations,"Combined generic screen differs")
        engines.append(weights)
    # First point support is a sufficient candidate subsystem. Select pivot
    # columns from its independent rows; exact replay on ALL columns is mandatory.
    ids=sorted(engines[0]);pt=POINTS[0];e=Coupled(pt,masters,set())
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
        eqs=[];rhs=[]
        for v in comp:
            i=eqby[v];r=equations[i];q=a.native(query[keys[i]]) if keys[i] in query else zero
            local={}
            for j,c in r.items():
                c=a.native(c)
                if j in comp:local[j]=c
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
        kind,ref=refs[i];r=project(regenerate(kind,ref),exact_normal)
        require(r==rows[i],"Independent full source replay")
        native_axpy(a,check,{k:a.native(v) for k,v in r.items()},neg(c))
        if count%100==0:w.j.check_host()
    exact=decode(native.canonical_row(a,check))
    samples=[evaluate(exact,pt)==want for pt,want in zip(POINTS,expected)]
    complete=set(exact)<=masters and all(samples)
    w.b.r.check_pins(pins)
    path=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(path,dict(status=STATUS,top=SEC,upper=upper,query=encode({k:F(v) for k,v in query0.items()}),
        exact_rule=encode(exact),source_replay_verified=True,independent_exact_combination_verified=complete,
        certificate_complete=complete,samples=samples,sample_points=POINTS,candidate_only=set(exact)<=masters,
        sampled_candidate_relations=[0,0],
        source_count=len(rows),support=sum(bool(c[0]) for c in weights.values()),sources=[dict(index=i,kind=refs[i][0],reference=refs[i][1]) for i in ids],
        weights=native.canonical_row(a,{(i,):c for i,c in weights.items() if c[0]}),block_sizes=list(map(len,comps)),
        code_sha256=file_hash(__file__),solver_sha256=file_hash(block.__file__),evidence=pins,
        conditional_on_pinned_substitutions=True,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,SEC,upper,complete,str(path),flush=True)
    require(complete,"Generic certificate did not close")
    return path

def validate_shared(r,masters=None):
    require(r["status"]==shared.STATUS and r["top"]==238 and r["code_sha256"]==SHARED_CODE
        and r["prior_leaf_receipts"]=={str(s):x[1] for s,x in shared.RECEIPTS.items()}
        and r["prior_joint_receipt_pinned"] and r["prior_localized_replay_verified"]
        and r["conditional_prior_joint_form"] and r["clean_generic_screen"] and r["candidate_relations"]==[0,0]
        and r["new_seed_count"]==40 and r["shared_237_rows"]==4874
        and not any(r[k] for k in ("production_inserted","full_closure_proven","promotion_ready")),"Shared final receipt")
    require(tuple(tuple(x["point"]) for x in r["witnesses"])==POINTS,"Shared final points")
    refs={x["index"]:x for x in r["sources"]}
    require(len(refs)==len(r["sources"])==1987 and all(r["evidence"].get(x["source_path"])==x["source_sha256"] for x in refs.values()),"Shared final source pins")
    for pt,w in zip(POINTS,r["witnesses"]):
        p=pt[0];ws=dict(w["weights"])
        require(w["localized_source_replay_verified"] and w["candidate_only"] and len(ws)==len(w["weights"]) and set(ws)==set(refs)
            and all(0<v<p for v in ws.values()) and w["remainder"]==w["original_target_remainder"],"Shared final witness")
        if masters is not None:require(set(sparse(w["remainder"],p))<=masters,"Shared final candidate scope")

if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--sector",type=int,choices=(237,238));ap.add_argument("--upper",action="store_true")
    args=ap.parse_args()
    require(not args.upper or args.sector==237,"--upper requires --sector 237")
    for s in (args.sector,) if args.sector else (238,237):run(s,args.upper)
