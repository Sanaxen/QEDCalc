"""Reoptimize cut lifts jointly with all retained lower and upper raw IBPs.

The previous fixed cut witness is independently replayed and lower result
reproduced before adding rows. Use homogeneous cut combinations to cancel
lower terms, and verified affine symmetries on actual residuals. No new IBP
generation; no exact-proof or retention claim.
"""
from examples.three_loop_stage5_vp05_remaining_cut_lower_bridge import *
from examples import three_loop_stage5_vp05_remaining_cut_lower_bridge as oldbridge

STATUS="VP05_REMAINING_CUT_JOINT_REOPT_NOT_RETENTION"
BRIDGE_CODE="0034a6b16ca738edb5e476185293906fa680e1b8049b1415b66b3c83b9f7fea4"
BRIDGE_REPORTS={
    237:("report_1798522656940449200.json","477be14f4c42bf20b5ecbd10dd8cac2c7a62114ce630cb97c11dd8038ca33729"),
    238:("report_1798522541164018200.json","e5439c39ed05fd099dd16ae063cc1fd9aa0c4cf60a7074119f30390b0fd34aaf"),
}
MAX_CUT_SYM_KEYS=1200
MAX_LOWER_MAP_ROWS=600
MAX_MAPS_PER_PAIR=2
MAX_IMAGE_TERMS=350


def validate_bridge(b,top,cutreceipt,masters=None):
    require(b["status"]==oldbridge.STATUS and b["top"]==top and b["cut_sector"]==cutreceipt["cut_sector"]
        and b["cut_sha256"]==CUT_REPORTS[top][1] and b["code_sha256"]==BRIDGE_CODE
        and b["cut_full_replay_verified"] and b["conditional_prior_upper_form"]==(top==237)
        and b["candidate_relations"]==[0,0] and not b["clean_generic_screen"]
        and not any(b[k] for k in ("production_inserted","full_closure_proven","promotion_ready")),"Bridge scope")
    stages=b["generated_stages"]
    require(len(stages)==6 and sum(x["seed_count"] for x in stages)==b["new_lower_seed_count"]==120
        and len({x["path"] for x in stages})==6 and all(b["evidence"].get(x["path"])==x["sha256"] for x in stages),
        "Bridge generated stages")
    refs={x["index"]:x for x in b["sources"]}
    require(len(refs)==len(b["sources"]) and all(0<=i<b["source_count"] for i in refs),"Bridge source indices")
    require(tuple(tuple(x["point"]) for x in b["witnesses"])==POINTS,"Bridge points")
    used=set()
    for pt,w,c in zip(POINTS,b["witnesses"],cutreceipt["witnesses"]):
        p=pt[0];full=sparse(c["cut_remainder"]+c["lower_remainder"],p)
        require(full==sparse(w["cut_full_remainder"],p) and w["lower_replay_verified"] and not w["candidate_only"],
            "Bridge cut replay")
        weights=dict(w["lower_weights"])
        require(len(weights)==len(w["lower_weights"]) and all(i in refs and 0<v<p for i,v in weights.items()),"Bridge weights")
        used.update(weights)
        if masters is not None:
            require(len(set(sparse(w["original_target_remainder"],p))-masters)=={237:270,238:111}[top],"Bridge free scope")
    require(used==set(refs),"Bridge source support")
    return stages


def joint_form(e,query,rows):
    """Obtain and independently replay a full-row modular witness."""
    form,weights=e.form(query,True);check=dict(query)
    for i,c in weights.items():axpy(check,rows[i],-c,e.p)
    require(check==form,"Joint source replay")
    return form,weights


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
    # Replay all six bridge batches in their original order. No new seeds.
    for item in bridge["generated_stages"]:
        data=link.load_pin(Path(item["path"]),item["sha256"])
        require(data["code_sha256"]==BRIDGE_CODE and len(data["records"])==item["rows"]
                and len({tuple(x["seed"]) for x in data["records"]})==item["seed_count"],"Bridge stage inventory")
        for rec in data["records"]:
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            require(sector(k)!=sec and descendant(k,sec) and (k,ij) not in seen,"Bridge stage seed")
            seen.add((k,ij));raw=decode(rec["raw"])
            require(all(descendant(j,sector(k)) for j in raw),"Bridge stage raw scope")
            insert(raw,dict(kind="raw_ibp",seed=k,derivative=ij,source_path=item["path"],
                source_sha256=item["sha256"],source_index=rec["index"],source_field="records"))
        forms=state("VP05_JOINT_BRIDGE_BATCH_REPLAY");w.j.check_host()
    require(len(refs)==bridge["source_count"] and [len(e.piv) for e in engines]==bridge["rank"],"Bridge rank replay")
    for n,e in enumerate(engines):
        form,weights=joint_form(e,projected[n],rows[n])
        prev=bridge["witnesses"][n]
        require(form==sparse(prev["remainder"],e.p) and weights==dict(prev["lower_weights"]) and
                projected[n]==sparse(prev["projected_remainder"],e.p),"Bridge lower replay")
    print("VP05_JOINT_BRIDGE_REPLAY_OK",SEC,flush=True)

    # Instead of fixing the earlier cut lift, allow the solver to combine all
    # exact-sector full rows with the independently replayed lower system.
    # Coupled orders same-sector columns before lower columns, so cut-null
    # combinations become new lower identities, with full provenance.
    queries=[project_mod({k:v%pt[0] for k,v in query0.items()},n) for n,pt in enumerate(POINTS)]
    def current(label):
        forms=[e.form(queries[n])[0] for n,e in enumerate(engines)]
        print(label,json.dumps(dict(top=SEC,rows=len(refs),points=[
            dict(rank=len(e.piv),free_by_sector=Counter(sector(k) for k in f if k not in masters),
                 candidate_relations=e.relations) for e,f in zip(engines,forms)])),flush=True)
        return forms

    upperitems=[(x,"exact_source_records") for x in top["sectors"]+joint["blocks"]]
    upperitems += [(x,"records") for x in diagnostic["generated_stages"]+prior_generated+frontier["generated_stages"]]
    upperitems=[(x,field) for x,field in upperitems if x["sector"]==sec]
    require(bool(upperitems),"Missing exact-sector sources")
    observed=set(query0)
    for item,field in upperitems:
        pin(item["path"],item["sha256"])
        data=link.load_pin(Path(item["path"]),item["sha256"])
        for count,rec in enumerate(data[field],1):
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            require(sector(k)==sec,"Upper source seed")
            if (k,ij) in seen:continue
            seen.add((k,ij));raw=decode(rec["raw"])
            require(all(descendant(j,sec) for j in raw),"Upper raw scope")
            observed.update(j for j in raw if sector(j)==sec)
            insert(raw,dict(kind="raw_ibp",seed=k,derivative=ij,source_path=item["path"],
                 source_sha256=item["sha256"],source_index=rec["index"],source_field=field))
            if count%300==0:w.j.check_host()
        forms=current("VP05_JOINT_UPPER_REUSE");w.j.check_host()
        if done(forms) or any(e.relations for e in engines):break
    # Reuse all eligible verified cut maps on observed columns, including
    # the selected map that was essential for 229. Never discard lower terms.
    maps_used=[]
    if not done(forms) and not any(e.relations for e in engines):
        for i,t in enumerate(cutreceipt["transforms"]):
            t,coords=coordinates(i,"cut")
            if tuple(coords)==tuple(Y):continue
            keys0=sorted((k for k in observed if sum(max(-v,0) for v in k)<=5),
                key=lambda k:(k not in query0,sum(abs(v) for v in k),k))[:MAX_CUT_SYM_KEYS]
            # Include the selected witness source even if it falls outside the cap.
            keys0=list(dict.fromkeys([tuple(x["key"]) for x in cutreceipt["sources"]
                if x["kind"]=="self_symmetry" and x["map_index"]==i]+keys0))
            for count,k in enumerate(keys0,1):
                img,row=symmetry_row(k,t["matched_lines"],coords,Y)
                if row:
                    insert(row,dict(kind="cut_symmetry",cut_report=str(cp0),cut_sha256=sha,
                        map_index=i,key=k,row=encode(row),transformed=encode(img)))
                if count%100==0:w.j.check_host()
            forms=current("VP05_JOINT_CUT_SYMMETRY");w.j.check_host()
            if done(forms) or any(e.relations for e in engines):break

    # Explore actual remaining strict-subsector columns through exact affine
    # isometries, including transfers between different sectors. Match
    # scalar supports first; transport arbitrary powers through the bijection.
    def scalar(s):return tuple(int(bool(s&(1<<i))) for i in range(12))
    grams=gram_maps(gram)
    knownsecs={sector(k) for k in set(known)|masters|set(added)|set(extra)}
    # All source sectors with a retained raw IBP pivot or an exact rule.
    available=knownsecs|{sector(k) for e in engines for k in e.piv}
    available={s for s in available if 0<s<256}
    @lru_cache(maxsize=128)
    def sector_maps(src):
        result=[]
        S=scalar(src)
        for dst in sorted(available|{src},key=lambda d:(d!=src,d not in knownsecs,d)):
            if src.bit_count()!=dst.bit_count():continue
            D=scalar(dst);dedup=set()
            for E in grams:
                for mapping,matched in maps(S,D,vectors,masses,E):
                    check_map(S,D,vectors,masses,gram,E,mapping,matched)
                    T=sp.Matrix(mapping).col_join(sp.zeros(2,3).row_join(sp.Matrix(E)))
                    sub={k:sum(T[i,j]*v for j,v in enumerate(identity.old.MOM)) for i,k in enumerate(identity.old.MOM)}
                    coords=tuple(sp.expand(identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m).subs(xmap,simultaneous=True)) for v,m in zip(mom,masses))
                    if coords==tuple(Y) or coords in dedup:continue
                    require(all(sp.expand(coords[i]-Y[j])==0 for i,j,s in matched),"Affine denominator map")
                    dedup.add(coords)
                    result.append((dict(src_sector=src,dst_sector=dst,external=E,
                        mapping=[[str(c) for c in r] for r in mapping],matched_lines=matched,
                        coordinate_polynomials=[str(c) for c in coords]),coords))
                    if len(dedup)>=MAX_MAPS_PER_PAIR:break
                if len(dedup)>=MAX_MAPS_PER_PAIR:break
            w.j.check_host()
        print("VP05_JOINT_AFFINE_MAPS",json.dumps(dict(top=SEC,source_sector=src,verified_maps=len(result))),flush=True)
        return result
    used_maps={};sym_seen=set()
    for iteration in range(2):
        if done(forms) or any(e.relations for e in engines) or len(sym_seen)>=MAX_LOWER_MAP_ROWS:break
        focus={k for f in forms for k in f if k not in masters and sector(k)!=sec and 0<sector(k)<256
               and sum(max(-v,0) for v in k)<=5}
        for count,k in enumerate(sorted(focus,key=lambda k:(-sector(k).bit_count(),sum(abs(v) for v in k),k)),1):
            choices=[]
            for t,coords in sector_maps(sector(k)):
                sig=(k,coords)
                if sig in sym_seen:continue
                img,row=symmetry_row(k,t["matched_lines"],coords,Y)
                if not row or len(img)>MAX_IMAGE_TERMS:continue
                # Prefer images already covered by the reused elimination or
                # exact rules. Do not privilege unverified identities.
                unknown=set()
                for n,e in enumerate(engines):
                    r=project_mod({j:v for j,c in img.items() if (v:=ev(n,c))},n)
                    unknown.update(set(e.form(r)[0])-masters)
                choices.append((len(unknown),len(img),t,coords,img,row))
            for _,_,t,coords,img,row in sorted(choices,key=lambda x:(x[0],x[1]))[:2]:
                sig=(k,coords)
                if sig in sym_seen:continue
                sym_seen.add(sig);tsig=(t["src_sector"],t["dst_sector"],coords)
                if tsig not in used_maps:used_maps[tsig]=len(maps_used);maps_used.append(t)
                insert(row,dict(kind="lower_affine",map_index=used_maps[tsig],key=k,row=encode(row),transformed=encode(img)))
                if len(sym_seen)>=MAX_LOWER_MAP_ROWS:break
            if count%20==0:
                forms=current("VP05_JOINT_LOWER_AFFINE_PROGRESS");w.j.check_host()
                if done(forms) or any(e.relations for e in engines):break
            if len(sym_seen)>=MAX_LOWER_MAP_ROWS:break
        forms=current("VP05_JOINT_LOWER_AFFINE");w.j.check_host()

    # Replay the original query (not a fixed cut remainder) against the full
    # projected source rows and separately compose the pinned 237 upper form.
    used=set();witnesses=[]
    for n,e in enumerate(engines):
        form,weights=joint_form(e,queries[n],rows[n]);used.update(weights)
        upper=next(x for x in frontier["witnesses"] if x["point"]==n and tuple(x["target"])==TARGETS[SEC][0])
        target_form=compose(SEC,sparse(upper["remainder"],e.p),form,masters,e.p)
        rec=dict(point=e.point,projected_query=sorted(queries[n].items()),weights=sorted(weights.items()),
            remainder=sorted(form.items()),original_target_remainder=sorted(target_form.items()),
            candidate_only=set(target_form)<=masters,full_projected_source_replay=True)
        for ex in e.relation_examples:
            rw=e.expand({i:(-c)%e.p for i,c in ex["deps"]});rw[ex["index"]]=1
            check={}
            for i,c in rw.items():axpy(check,rows[n][i],c,e.p)
            require(check==dict(ex["row"]),"Joint candidate relation replay")
            used.update(rw);rec.setdefault("candidate_relations",[]).append(dict(weights=sorted(rw.items()),row=sorted(check.items())))
        witnesses.append(rec)
    w.b.r.check_pins(pins);w.j.check_host()
    dest=root/"vp05_stage5_remaining_cut_joint_reopt";dest.mkdir(exist_ok=True)
    path=dest/f"report_{time.time_ns()}.json"
    clean=all(x["candidate_only"] for x in witnesses) and not any(e.relations for e in engines)
    w.j.cov.save_report(path,dict(status=STATUS,top=SEC,cut_sector=sec,bridge_report=str(bp),bridge_sha256=bsha,
        cut_report=str(cp0),cut_sha256=sha,code_sha256=file_hash(__file__),bridge_replay_verified=True,
        conditional_prior_upper_form=SEC==237,rank=[len(e.piv) for e in engines],
        lower_affine_rows=len(sym_seen),transforms=maps_used,source_count=len(refs),sources=[refs[i] for i in sorted(used)],
        candidate_relations=[e.relations for e in engines],witnesses=witnesses,
        clean_generic_screen=clean,new_ibp_seeds=0,evidence=pins,production_inserted=False,
        full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(top=SEC,clean_generic_screen=clean,lower_affine_rows=len(sym_seen),
        residuals=[len(set(dict(x["original_target_remainder"]))-masters) for x in witnesses],
        candidate_relations=[e.relations for e in engines],path=str(path))),flush=True)


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--sector",type=int,choices=(237,238))
    args=ap.parse_args()
    for s in (args.sector,) if args.sector else (238,237):run(s)
