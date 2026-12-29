"""Exact factorized-leaf rules and targeted nonfactorized lower IBP screen.

Independently replay selected prior joint modular proof on pinned rows.
Analytically reduce independent one-loop sectors, then focus only the actual
remaining nonfactorized lower sectors. No full target exact-proof claim.
"""
from examples.three_loop_stage5_vp05_remaining_cut_joint_reopt import *
from examples import three_loop_stage5_vp05_remaining_cut_joint_reopt as jointmod
from examples import three_loop_stage5_vp05_remaining_factorized_leaf as leaf

STATUS="VP05_REMAINING_FACTORIZED_LEAF_BRIDGE_NOT_RETENTION"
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
    projected=[project_mod({k:v%pt[0] for k,v in query0.items()},n) for n,pt in enumerate(POINTS)]
    weights=[dict(x["weights"]) for x in jointreceipt["witnesses"]]
    for count,ref in enumerate(jointreceipt["sources"],1):
        raw=raw_ref(ref)
        for n,pt in enumerate(POINTS):
            c=weights[n].get(ref["index"],0)
            if c:axpy(projected[n],project_mod({k:v for k,b in raw.items() if (v:=ev(n,b))},n),-c,pt[0])
        if count%500==0:
            print("VP05_LEAF_JOINT_REPLAY",SEC,count,len(jointreceipt["sources"]),flush=True);w.j.check_host()
    for n,pt in enumerate(POINTS):
        require(projected[n]==sparse(jointreceipt["witnesses"][n]["remainder"],pt[0]),"Prior joint full replay")
    inventory.cache_clear()
    print("VP05_LEAF_JOINT_REPLAY_OK",SEC,flush=True)
    analytic=[analytic_project(row,n,masters) for n,row in enumerate(projected)]
    print("VP05_LEAF_ANALYTIC",json.dumps(dict(top=SEC,points=[
        dict(terms=len(r),free_by_sector=Counter(sector(k) for k in r if k not in masters)) for r in analytic])),flush=True)
    # Analytic results of every projected original remainder recorded
    # separately, so a later certificate can reconstruct the composition.
    analytic_rules=[]
    for k in sorted(set().union(*map(set,projected))-masters):
        if sector(k) in LEAF_SECTORS:
            rule=leaf.reduce(k);require(rule is not None and set(rule)<=masters,"Leaf target rule")
            analytic_rules.append(dict(target=k,row=encode({j:F.from_sympy(v) for j,v in rule.items()})))
    focussec={228} if SEC==237 else {236}
    require(all(sector(k) in focussec for r in analytic for k in r if k not in masters),"Unexpected post-analytic free sector")
    engines=[Coupled(pt,masters,set()) for pt in POINTS];rows=[[],[]];refs=[];seen=set()
    @lru_cache(maxsize=65536)
    def leaf_normal(n,k):
        return analytic_project(modular_rule(n,k),n,masters)
    def insert(raw,ref):
        idx=len(refs);refs.append(dict(index=idx,**ref))
        for n,e in enumerate(engines):
            r={}
            for k,b in raw.items():
                v=ev(n,b)
                if v:axpy(r,leaf_normal(n,k),v,e.p)
            rows[n].append(r);e.insert(r,idx)
    def state(label):
        f=[e.form(analytic[n])[0] for n,e in enumerate(engines)]
        print(label,json.dumps(dict(top=SEC,rows=len(refs),points=[
            dict(rank=len(e.piv),free_by_sector=Counter(sector(k) for k in r if k not in masters),candidate_relations=e.relations)
            for e,r in zip(engines,f)])),flush=True)
        return f
    def done(f):return all(set(r)<=masters for r in f) and not any(e.relations for e in engines)
    forms=state("VP05_LEAF_START")
    items=[(x,"exact_source_records") for x in top["sectors"]+joint["blocks"]]
    items += [(x,"records") for x in diagnostic["generated_stages"]+prior_generated+frontier["generated_stages"]]
    # Reuse all physical strict subsector sources, including 228/236, plus
    # the 120 previously generated bridge seeds. Analytic rules normalize
    # any factorizable descendants; this is a much smaller separate engine.
    for item,field in items:
        if item["sector"] in focussec or any(item["sector"]&s==item["sector"] for s in focussec):
            data=link.load_pin(Path(item["path"]),item["sha256"])
            pin(item["path"],item["sha256"])
            for count,rec in enumerate(data[field],1):
                k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
                if (k,ij) in seen:continue
                require(sector(k)==item["sector"],"Localized source scope")
                seen.add((k,ij));insert(decode(rec["raw"]),dict(kind="raw_ibp",seed=k,derivative=ij,
                    source_path=item["path"],source_sha256=item["sha256"],source_index=rec["index"],source_field=field))
                if count%300==0:w.j.check_host()
            forms=state("VP05_LEAF_REUSE")
            if done(forms) or any(e.relations for e in engines):break
    if not done(forms) and not any(e.relations for e in engines):
        for item in bridge["generated_stages"]:
            data=link.load_pin(Path(item["path"]),item["sha256"]);pin(item["path"],item["sha256"])
            for rec in data["records"]:
                k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
                if (k,ij) in seen or not any(descendant(k,s) for s in focussec):continue
                seen.add((k,ij));insert(decode(rec["raw"]),dict(kind="raw_ibp",seed=k,derivative=ij,
                    source_path=item["path"],source_sha256=item["sha256"],source_index=rec["index"],source_field="records"))
            forms=state("VP05_LEAF_BRIDGE_REUSE");w.j.check_host()
    dest=root/"vp05_stage5_remaining_factorized_leaf_bridge";dest.mkdir(exist_ok=True)
    code=file_hash(__file__);leafcode=file_hash(leaf.__file__)
    fingerprint=hashlib.sha256(f"{SEC}:{jsha}:{code}:{leafcode}".encode()).hexdigest()
    checkpoint=dest/f"sector{SEC}_{fingerprint}_checkpoint.json";generated=[]
    def apply_stage(item):
        pin(item["path"],item["sha256"]);data=link.load_pin(Path(item["path"]),item["sha256"])
        require(data["fingerprint"]==fingerprint and len(data["records"])==item["rows"] and
            len({tuple(r["seed"]) for r in data["records"]})==item["seed_count"],"Leaf checkpoint scope")
        for rec in data["records"]:
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            require(sector(k) in focussec and (k,ij) not in seen,"Leaf seed scope")
            seen.add((k,ij));raw=decode(rec["raw"])
            require(all(descendant(j,sector(k)) for j in raw),"Leaf raw scope")
            insert(raw,dict(kind="raw_ibp",seed=k,derivative=ij,source_path=item["path"],
                source_sha256=item["sha256"],source_index=rec["index"],source_field="records"))
        w.j.check_host()
    if checkpoint.exists():
        ck=json.loads(checkpoint.read_text(encoding="utf-8"));require(ck["fingerprint"]==fingerprint,"Leaf resume id")
        generated=ck["stages"];require(sum(x["seed_count"] for x in generated)<=BUDGET[SEC],"Leaf seed cap")
        for item in generated:
            require(Path(item["path"]).resolve().parent==dest.resolve(),"Leaf checkpoint path")
            apply_stage(item);forms=state("VP05_LEAF_RESUME")
    while not done(forms) and not any(e.relations for e in engines):
        remain=BUDGET[SEC]-sum(x["seed_count"] for x in generated)
        if remain<=0:break
        focus={k for r in forms for k in r if k not in masters and sector(k) in focussec}
        plan=oldbridge.lower_plan(focus,seen,tuple(sorted(kernel)),min(BATCH,remain))
        if not plan:break
        fresh=[]
        for k in plan:
            for ij in sorted(kernel):
                if (k,ij) in seen:continue
                original=w.f.p.q.exact_row(k,kernel[ij],*ij)
                raw={j:F.from_sympy(w.sp.sympify(v)) for j,v in original.items() if v!=0}
                require(all(descendant(j,sector(k)) for j in raw),"Localized new source")
                fresh.append(dict(index=len(fresh),seed=k,derivative=ij,raw=encode(raw)))
            w.j.check_host()
        path=dest/f"sector{SEC}_localized_{time.time_ns()}.json"
        w.j.cov.save_report(path,dict(fingerprint=fingerprint,records=fresh))
        generated.append(dict(path=str(path),sha256=file_hash(path),seed_count=len(plan),rows=len(fresh)))
        tmp=checkpoint.with_suffix(".tmp");tmp.write_text(json.dumps(dict(fingerprint=fingerprint,stages=generated)),encoding="utf-8")
        os.replace(tmp,checkpoint);apply_stage(generated[-1]);forms=state("VP05_LEAF_BATCH")
    used=set();witnesses=[]
    for n,e in enumerate(engines):
        form,weights=jointmod.joint_form(e,analytic[n],rows[n]);used.update(weights)
        u=next(x for x in frontier["witnesses"] if x["point"]==n and tuple(x["target"])==TARGETS[SEC][0])
        target=compose(SEC,sparse(u["remainder"],e.p),form,masters,e.p)
        witness=dict(point=e.point,analytic_remainder=sorted(analytic[n].items()),
            weights=sorted(weights.items()),remainder=sorted(form.items()),original_target_remainder=sorted(target.items()),
            candidate_only=set(target)<=masters,localized_source_replay_verified=True)
        for ex in e.relation_examples:
            rw=e.expand({i:(-c)%e.p for i,c in ex["deps"]});rw[ex["index"]]=1
            check={}
            for i,c in rw.items():axpy(check,rows[n][i],c,e.p)
            require(check==dict(ex["row"]),"Localized candidate relation replay")
            used.update(rw);witness.setdefault("candidate_relations",[]).append(dict(weights=sorted(rw.items()),row=sorted(check.items())))
        witnesses.append(witness)
    w.b.r.check_pins(pins);w.j.check_host()
    path=dest/f"report_{time.time_ns()}.json"
    clean=all(x["candidate_only"] for x in witnesses) and not any(e.relations for e in engines)
    w.j.cov.save_report(path,dict(status=STATUS,top=SEC,prior_joint_report=str(jp0),prior_joint_sha256=jsha,
        code_sha256=code,analytic_code_sha256=leafcode,prior_joint_replay_verified=True,
        analytic_rules=analytic_rules,analytic_regression_rows=105,conditional_prior_upper_form=SEC==237,
        source_count=len(refs),sources=[refs[i] for i in sorted(used)],rank=[len(e.piv) for e in engines],
        new_seed_count=sum(x["seed_count"] for x in generated),generated_stages=generated,
        candidate_relations=[e.relations for e in engines],witnesses=witnesses,
        clean_generic_screen=clean,evidence=pins,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(top=SEC,clean_generic_screen=clean,
        residuals=[len(set(dict(x["original_target_remainder"]))-masters) for x in witnesses],
        candidate_relations=[e.relations for e in engines],path=str(path))),flush=True)


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--sector",type=int,choices=(237,238))
    args=ap.parse_args()
    for s in (args.sector,) if args.sector else (238,237):run(s)
