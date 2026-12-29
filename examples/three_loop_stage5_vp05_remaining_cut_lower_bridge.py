"""Lift both successful modular cut witnesses into a lower-sector reduction.

No exact certificate or retention claim. Prior 237 upper target form is a
pinned conditional input; the new cut weights are replayed on raw full rows.
Do not generate more top-sector seeds.
"""
from examples.three_loop_stage5_vp05_remaining_last_two_novel_frontier import *
from examples import three_loop_stage5_vp05_remaining_cut_diagnostic as cutmod

STATUS="VP05_REMAINING_CUT_LOWER_BRIDGE_NOT_RETENTION"
CUT_CODE="0ac2801785f3744ba4ad5934fe40abeb3d104505c54fe3499d1e679daf5e48a4"
CUT_REPORTS={
    237:("report_1798521094305147300.json","c2e5e14ac0bf3c15c5ab027c4676451acffa5a70ec87dccb70758208dff30191"),
    238:("report_1798521134627819300.json","c6e468874a5835d3daf5abe86bbc453f3874ad6669c8e2f0eabf12d4b904527f"),
}
MAX_NEW_LOWER_SEEDS=120
BATCH=20

def validate_cut(receipt,top,masters=None):
    sec,expression=cutmod.query(top)
    require(receipt["status"]==cutmod.STATUS and receipt["top"]==top and receipt["cut_sector"]==sec
            and receipt["code_sha256"]==CUT_CODE and receipt["prior_sha256"]==cutmod.REPORTS[top][1]
            and receipt["candidate_relations"]==[0,0] and receipt["singular_source_indices"]==[[],[]]
            and not any(receipt[k] for k in ("production_inserted","full_closure_proven","promotion_ready")),
            "Cut receipt scope")
    cm=set(map(tuple,receipt["cut_masters"]))
    require(len(cm)==cutmod.EXPECTED[sec] and all(sector(k)==sec for k in cm) and not cm&set(expression),
            "Cut candidate inventory")
    if masters is not None:require(cm=={k for k in masters if sector(k)==sec},"Manifest cut candidates")
    sources={x["index"]:x for x in receipt["sources"]}
    require(len(sources)==len(receipt["sources"]) and all(0<=i<receipt["row_count"] for i in sources),"Cut source indices")
    used=set()
    require(tuple(tuple(x["point"]) for x in receipt["witnesses"])==POINTS,"Cut points")
    for pt,x in zip(POINTS,receipt["witnesses"]):
        p=pt[0];weights=dict(x["weights"])
        require(x["candidate_only_cut"] and x["full_source_replay"] and len(weights)==len(x["weights"])
                and bool(weights) and all(i in sources and 0<c<p for i,c in weights.items()),"Cut witness")
        used.update(weights)
        require(sparse(x["expression"],p)=={k:v%p for k,v in expression.items()} and
                set(sparse(x["cut_remainder"],p))<=cm and
                all(sector(k)!=sec and descendant(k,sec) for k in sparse(x["lower_remainder"],p)),
                "Cut/lower partition")
    require(used==set(sources),"Cut selected source inventory")
    for x in sources.values():
        if x["kind"]=="raw_ibp":
            require(sector(x["seed"])==sec and receipt["evidence"].get(x["source_path"])==x["source_sha256"],
                    "Cut raw provenance")
        else:require(x["kind"]=="self_symmetry" and sector(x["key"])==sec,"Cut symmetry scope")
    return sec,expression


def replay_cut(receipt,top,get_raw,masters=None,check_host=lambda:None):
    sec,query0=validate_cut(receipt,top,masters)
    forms=[{k:v%pt[0] for k,v in query0.items()} for pt in POINTS]
    weights=[dict(x["weights"]) for x in receipt["witnesses"]]
    value=lru_cache(maxsize=65536)(mod_value)
    for count,ref in enumerate(receipt["sources"],1):
        row=get_raw(ref)
        require(all(descendant(k,sec) for k in row),"Full cut source scope")
        for n,pt in enumerate(POINTS):
            c=weights[n].get(ref["index"],0)
            if c:axpy(forms[n],{k:v for k,b in row.items() if (v:=value(b,pt))},-c,pt[0])
        if count%100==0:check_host()
    for n,(pt,x) in enumerate(zip(POINTS,receipt["witnesses"])):
        require(cutmod.cut(forms[n],sec)==sparse(x["cut_remainder"],pt[0]) and
                {k:v for k,v in forms[n].items() if sector(k)!=sec}==sparse(x["lower_remainder"],pt[0]),
                "Independent full cut witness replay")
    return forms


def lower_plan(residuals,seen,derivatives,limit):
    """Only actual post-lift lower-sector free columns and immediate neighbors."""
    def valid(k):
        return (sector(k)>0 and sum(max(x,0) for x in k)<=12 and sum(max(-x,0) for x in k)<=9)
    direct={k for k in residuals if valid(k)}
    nearby=set()
    for k in direct:
        for i in range(12):
            for delta in (-1,1):
                j=list(k);j[i]+=delta;j=tuple(j)
                if sector(j)==sector(k) and valid(j):nearby.add(j)
    def order(k):return (-sector(k).bit_count(),sum(abs(v) for v in k),k)
    return [k for k in sorted(direct,key=order)+sorted(nearby-direct,key=order)
            if any((k,ij) not in seen for ij in derivatives)][:limit]


def compose(top,upper,cut_form,masters,p):
    if top==238:
        require(upper=={TARGETS[top][0]:1},"238 prior original target")
        return dict(cut_form)
    a,b=RESIDUALS[top];require(set(upper)-masters=={a,b} and (upper[a]+upper[b])%p==0,
                                "237 pinned antisymmetric form")
    out={k:v for k,v in upper.items() if k in masters}
    axpy(out,cut_form,upper[a],p)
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

    full=replay_cut(cutreceipt,SEC,cut_raw,masters,w.j.check_host)
    inventory.cache_clear();w.j.check_host()
    print("VP05_CUT_FULL_REPLAY",json.dumps(dict(top=SEC,terms=[len(r) for r in full])),flush=True)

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

    # First reduce the restored lower terms with the pinned exact rules.
    projected=[project_mod(row,n) for n,row in enumerate(full)]
    print("VP05_CUT_PROJECTED_LOWER",json.dumps(dict(top=SEC,points=[
        dict(terms=len(r),free_by_sector=Counter(sector(k) for k in r if k not in masters))
        for r in projected])),flush=True)
    # Strict lower-sector rows only: the upper cut is already resolved.
    # Reject any projected noncandidate outside the original lower domain from
    # seed expansion, but retain it visibly as an unresolved term.
    engines=[Coupled(pt,masters,set()) for pt in POINTS]
    refs=[];rows=[[],[]];seen=set()
    def insert(raw,ref):
        idx=len(refs);refs.append(dict(index=idx,**ref))
        for n,e in enumerate(engines):
            row=project_mod({k:v for k,b in raw.items() if (v:=ev(n,b))},n)
            rows[n].append(row);e.insert(row,idx)

    def state(label):
        forms=[e.form(projected[n])[0] for n,e in enumerate(engines)]
        print(label,json.dumps(dict(top=SEC,rows=len(refs),points=[
            dict(rank=len(e.piv),free_by_sector=Counter(sector(k) for k in f if k not in masters),
                 candidate_relations=e.relations) for e,f in zip(engines,forms)])),flush=True)
        return forms
    def done(forms):return all(set(f)<=masters for f in forms) and not any(e.relations for e in engines)
    forms=state("VP05_CUT_LOWER_START")
    inventories=[(x,"exact_source_records") for x in top["sectors"]+joint["blocks"]]
    inventories += [(x,"records") for x in diagnostic["generated_stages"]+prior_generated+frontier["generated_stages"]]
    inventories=[(x,field) for x,field in inventories if x["sector"]!=sec and x["sector"]&sec==x["sector"]]
    for item,field in sorted(inventories,key=lambda t:(t[0]["sector"].bit_count(),t[0]["sector"])):
        if done(forms) or any(e.relations for e in engines):break
        pin(item["path"],item["sha256"])
        data=link.load_pin(Path(item["path"]),item["sha256"])
        for count,rec in enumerate(data[field],1):
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            require(sector(k)==item["sector"],"Lower raw seed")
            if (k,ij) in seen:continue
            seen.add((k,ij))
            raw=decode(rec["raw"])
            require(all(descendant(j,item["sector"]) for j in raw),"Lower raw scope")
            insert(raw,dict(kind="raw_ibp",seed=k,derivative=ij,source_path=item["path"],
                source_sha256=item["sha256"],source_index=rec["index"],source_field=field))
            if count%300==0:w.j.check_host()
        forms=state("VP05_CUT_LOWER_REUSE");w.j.check_host()
    # A selected prior strict-subsector symmetry may be necessary.
    if not done(forms) and not any(e.relations for e in engines):
        for ref in frontier["sources"]:
            if ref["kind"]=="self_symmetry" and sector(ref["key"])!=sec and descendant(ref["key"],sec):
                insert(symmetry(ref,"frontier"),dict(kind="prior_symmetry",prior_report=str(pnew),
                    prior_sha256=cutmod.REPORTS[SEC][1],prior_index=ref["index"],key=ref["key"]))
        forms=state("VP05_CUT_LOWER_SYMMETRY")
    dest=root/"vp05_stage5_remaining_cut_lower_bridge";dest.mkdir(exist_ok=True)
    generated=[]
    # Bounded, targeted lower seed generation. No same-cut or upper expansion.
    # Save each batch before insertion; later runs can reuse the immutable
    # batch files via the checkpoint, which is bound to both inputs and code.
    code=file_hash(__file__);fingerprint=hashlib.sha256(f"{SEC}:{sha}:{code}".encode()).hexdigest()
    checkpoint=dest/f"sector{SEC}_{fingerprint}_checkpoint.json"
    if checkpoint.exists():
        ck=json.loads(checkpoint.read_text(encoding="utf-8"))
        require(ck["fingerprint"]==fingerprint,"Lower checkpoint id")
        generated=ck["stages"]
        require(sum(x["seed_count"] for x in generated)<=MAX_NEW_LOWER_SEEDS and
                len({x["path"] for x in generated})==len(generated),"Lower checkpoint bound")
        for item in generated:
            require(Path(item["path"]).resolve().parent==dest.resolve(),"Lower checkpoint path")
            pin(item["path"],item["sha256"])
            data=link.load_pin(Path(item["path"]),item["sha256"])
            require(data["fingerprint"]==fingerprint and len({tuple(x["seed"]) for x in data["records"]})==item["seed_count"]
                    and len(data["records"])==item["rows"],"Lower checkpoint inventory")
            for rec in data["records"]:
                k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
                require(sector(k)!=sec and descendant(k,sec) and (k,ij) not in seen,"Lower checkpoint seed")
                seen.add((k,ij));raw=decode(rec["raw"])
                require(all(descendant(j,sector(k)) for j in raw),"Lower checkpoint raw scope")
                insert(raw,dict(kind="raw_ibp",seed=k,derivative=ij,source_path=item["path"],
                     source_sha256=item["sha256"],source_index=rec["index"],source_field="records"))
            forms=state("VP05_CUT_LOWER_RESUME");w.j.check_host()
    while not done(forms) and not any(e.relations for e in engines):
        budget=MAX_NEW_LOWER_SEEDS-sum(x["seed_count"] for x in generated)
        if budget<=0:break
        focus={k for f in forms for k in f if k not in masters and sector(k)!=sec and descendant(k,sec)}
        plan=lower_plan(focus,seen,tuple(sorted(kernel)),min(BATCH,budget))
        if not plan:break
        fresh=[]
        for k in plan:
            for ij in sorted(kernel):
                if (k,ij) in seen:continue
                original=w.f.p.q.exact_row(k,kernel[ij],*ij)
                raw={j:F.from_sympy(w.sp.sympify(v)) for j,v in original.items() if v!=0}
                require(all(descendant(j,sector(k)) for j in raw),"New strict lower raw scope")
                fresh.append(dict(index=len(fresh),seed=k,derivative=ij,raw=encode(raw)))
            w.j.check_host()
        path=dest/f"sector{SEC}_lower_sources_{time.time_ns()}.json"
        w.j.cov.save_report(path,dict(fingerprint=fingerprint,code_sha256=code,records=fresh))
        h=file_hash(path);pin(path,h)
        generated.append(dict(path=str(path),sha256=h,seed_count=len(plan),rows=len(fresh)))
        tmp=checkpoint.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(fingerprint=fingerprint,stages=generated)),encoding="utf-8")
        os.replace(tmp,checkpoint)
        for rec in fresh:
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"]);seen.add((k,ij))
            insert(decode(rec["raw"]),dict(kind="raw_ibp",seed=k,derivative=ij,source_path=str(path),
                source_sha256=h,source_index=rec["index"],source_field="records"))
        forms=state("VP05_CUT_LOWER_BATCH");w.j.check_host()

    used=set();witnesses=[]
    for n,e in enumerate(engines):
        form,weights=e.form(projected[n],True);replay=dict(projected[n])
        for i,c in weights.items():axpy(replay,rows[n][i],-c,e.p)
        require(replay==form,"Lower witness replay")
        used.update(weights)
        # 237 uses the previous pinned full target witness as a conditional
        # input; this diagnostic does not independently replay its 21736 rows.
        upper=next(x for x in frontier["witnesses"] if x["point"]==n and tuple(x["target"])==TARGETS[SEC][0])
        target_form=compose(SEC,sparse(upper["remainder"],e.p),form,masters,e.p)
        witness=dict(point=e.point,cut_full_remainder=sorted(full[n].items()),
            projected_remainder=sorted(projected[n].items()),lower_weights=sorted(weights.items()),
            remainder=sorted(form.items()),original_target_remainder=sorted(target_form.items()),
            candidate_only=set(target_form)<=masters,lower_replay_verified=True)
        for ex in e.relation_examples:
            rw=e.expand({i:(-c)%e.p for i,c in ex["deps"]});rw[ex["index"]]=1
            check={}
            for i,c in rw.items():axpy(check,rows[n][i],c,e.p)
            require(check==dict(ex["row"]),"Lower candidate relation replay")
            used.update(rw);witness.setdefault("candidate_relations",[]).append(dict(weights=sorted(rw.items()),row=sorted(check.items())))
        witnesses.append(witness)
    w.b.r.check_pins(pins);w.j.check_host()
    path=dest/f"report_{time.time_ns()}.json"
    clean=all(x["candidate_only"] for x in witnesses) and not any(e.relations for e in engines)
    w.j.cov.save_report(path,dict(status=STATUS,top=SEC,cut_sector=sec,cut_report=str(cp0),
        cut_sha256=sha,code_sha256=code,rank=[len(e.piv) for e in engines],
        cut_full_replay_verified=True,conditional_prior_upper_form=SEC==237,
        new_lower_seed_count=sum(x["seed_count"] for x in generated),generated_stages=generated,
        candidate_relations=[e.relations for e in engines],witnesses=witnesses,
        sources=[refs[i] for i in sorted(used)],source_count=len(refs),
        clean_generic_screen=clean,evidence=pins,production_inserted=False,
        full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(top=SEC,clean_generic_screen=clean,
        residuals=[len(set(dict(x["original_target_remainder"]))-masters) for x in witnesses],
        candidate_relations=[e.relations for e in engines],path=str(path))),flush=True)


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--sector",type=int,choices=(237,238))
    args=ap.parse_args()
    for s in (args.sector,) if args.sector else (238,237):run(s)
