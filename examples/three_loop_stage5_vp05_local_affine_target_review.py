"""Local exact affine numerator transfers; no full-boundary retention inference."""
import itertools
import json
import sys
import time
from collections import defaultdict,Counter
from functools import lru_cache
from fractions import Fraction
from pathlib import Path
from examples.three_loop_stage5_vp05_203_independent_audit import F, decode, encode, project, file_hash, require
from examples.three_loop_stage5_vp05_205_integrated_review import det3,inverse3,sector

SHA="b811b9266f8cf71155c2f7fc090dc95f2a59575e24e7357e8a2fe2abafe4cb22"
STATUS="VP05_LOCAL_AFFINE_TARGET_REVIEW_NOT_RETENTION"


def positive(k):return tuple(max(v,0) for v in k)
def degree(k):return sum(max(-v,0) for v in k)


def signature(base,masses):
    return tuple(sorted((str(m),p) for m,p in zip(masses,base) if p))


def local_maps(src,dst,vectors,masses):
    """Unit-Jacobian affine maps preserving the full positive-line powers."""
    sl=[i for i,x in enumerate(src) if x];dl=[i for i,x in enumerate(dst) if x]
    if signature(src,masses)!=signature(dst,masses):return
    base=next((ids for ids in itertools.combinations(sl,3)
               if det3([vectors[i][:3] for i in ids])),None)
    if base is None:return
    ai=inverse3([vectors[i][:3] for i in base])
    options=[[j for j in dl if (str(masses[j]),dst[j])==(str(masses[i]),src[i])] for i in base]
    seen=set()
    for dest in itertools.product(*options):
        if len(set(dest))!=3:continue
        for signs in itertools.product((-1,1),repeat=3):
            b=[tuple(signs[h]*vectors[j][c]-(vectors[base[h]][c] if c>=3 else 0)
                    for c in range(5)) for h,j in enumerate(dest)]
            mapping=tuple(tuple(sum(ai[i][j]*b[j][c] for j in range(3)) for c in range(5)) for i in range(3))
            if mapping in seen or abs(det3([r[:3] for r in mapping]))!=1:continue
            seen.add(mapping)
            used=set();matched=[]
            changed=[]
            for i,v in enumerate(vectors):
                q=tuple(sum(v[h]*mapping[h][c] for h in range(3))+(v[c] if c>=3 else 0) for c in range(5))
                changed.append(q)
                if i not in sl:continue
                matches=[j for j in dl if j not in used and (str(masses[i]),src[i])==(str(masses[j]),dst[j])
                         and (q==vectors[j] or q==tuple(-x for x in vectors[j]))]
                if len(matches)!=1:break
                j=matches[0];used.add(j);matched.append((i,j,1 if q==vectors[j] else -1))
            if len(used)==len(sl)==len(dl):
                yield mapping,changed,matched


def inverse_mapping(mapping):
    a=inverse3([row[:3] for row in mapping])
    return tuple(tuple(a[i][c] if c<3 else -sum(a[i][j]*mapping[j][c] for j in range(3))
                       for c in range(5)) for i in range(3))


def mapped_base(key,matched):
    dst=[0]*len(key)
    for i,j,sgn in matched:
        dst[j]=max(key[i],0)
    return tuple(dst)


def numerator_image(key,base,coordinates,Y,sp):
    expr=sp.prod(coordinates[i]**(-v) for i,v in enumerate(key) if v<0)
    poly=sp.Poly(expr,*Y)
    row={}
    for powers,c in poly.terms():
        k=tuple(v-p for v,p in zip(base,powers))
        q=F.from_sympy(c)
        if q:row[k]=q
    return row


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_vp05_residual_identity as identity
    from examples.three_loop_stage5_vp05_203_ten_audited_integration import read_rules
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    w.j.check_host()
    path=link.ROOT/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json"
    old=link.load_pin(path,SHA)
    pins=dict(old["evidence"]);pins[str(path)]=SHA;w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    missing={tuple(k) for x in old["s_gaps"] for k in x["unresolved"]}
    require(len(masters)==63 and len(missing)==21,"Target scope")
    known={k:{k:F.one} for k in masters};provenance={k:"candidate_identity" for k in masters}
    def add(k,row,source):
        k=link.key(k)
        require(set(row)<=masters,"Rule support")
        if k in masters:require(row=={k:F.one},"Candidate rule")
        if k not in known:
            known[k]=row;provenance[k]=source
    parent=link.load_pin(link.PARENT,link.PARENT_SHA)
    for k,r in parent["integrated_rules"]:add(k,decode(r),"parent")
    ten=link.load_pin(link.TEN,link.TEN_SHA)
    for k,r in read_rules(ten["conditional_exact_rules"]).items():add(k,r,"ten_audited")
    quad=link.load_pin(link.QUAD,link.QUAD_SHA)
    for x in quad["exact_rules"]:add(x["target"],decode(x["row"]),"analytic")
    for k,r in quad["auxiliary_exact_rules"]:add(k,decode(r),"analytic_auxiliary")
    saved=link.load_pin(link.SAVED,link.SAVED_SHA)
    for x in saved["results"]:
        cert=link.load_pin(Path(x["path"]),x["sha256"])
        add(x["exponents"],decode(cert["candidate_remainder"]),x["path"])
    for k,r in old["sector205_rules"]:add(k,decode(r),"sector205_audited")
    require(not missing&set(known),"Missing inventory conflicts")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    sp=identity.sp;mom=[identity.f.a.momentum(x) for x in props]
    masses=[x.mass for x in props]
    vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(x) for x in identity.old.MOM]) for v in mom]
    require(all(sp.expand(v-sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)))==0
                for v,row in zip(mom,vectors)),"Momentum linearity")
    polys=[identity.polynomial(v,m) for v,m in zip(mom,masses)]
    X=list(identity.old.X);Y=sp.symbols("Y0:12")
    A=sp.Matrix(polys).jacobian(X)
    require(A.shape==(12,12) and A.det()!=0,"Scalar product coordinates")
    offsets=sp.Matrix(polys)-A*sp.Matrix(X)
    require(all(not sp.expand(v).has(*X) for v in offsets),"Affine basis")
    xmap=dict(zip(X,A.inv()*(sp.Matrix(Y)-offsets)))
    bases=defaultdict(set)
    for k in known:bases[signature(positive(k),masses)].add(positive(k))
    @lru_cache(maxsize=128)
    def coordinates(mapping):
        sub={identity.old.MOM[i]:sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM))
             for i,row in enumerate(mapping)}
        out=[]
        for v,m in zip(mom,masses):
            p=identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m)
            q=sp.expand(p.subs(xmap,simultaneous=True))
            require(not q.has(*X) and sp.Poly(q,*Y).total_degree()<=1,"Affine numerator coordinate")
            out.append(q)
        return tuple(out)
    records=[];new={}
    for k in sorted(missing,key=lambda k:(sector(k).bit_count(),sector(k),degree(k),k)):
        src=positive(k);best=None;found=None;trials=0
        options=sorted(bases[signature(src,masses)],key=lambda b:(sector(b)!=sector(k),b))
        for dst in options:
            for mapping,changed,matched in local_maps(src,dst,vectors,masses):
                trials+=1
                coords=coordinates(mapping)
                # Check active denominators in the exact scalar-product basis.
                require(all(sp.expand(coords[i]-Y[j])==0 for i,j,sgn in matched),"Denominator map")
                row=numerator_image(k,dst,coords,Y,sp)
                if row=={k:F.one}:continue
                unknown=set(row)-set(known)
                score=(len(unknown),len(row))
                record=dict(destination_base=dst,mapping=[[str(c) for c in r] for r in mapping],
                    matched_lines=matched,transformed=encode(row),unresolved=sorted(unknown),score=score)
                if best is None or score<tuple(best["score"]):best=record
                if not unknown:
                    reduced=project(row,lambda j:known[j])
                    require(set(reduced)<=masters,"Transferred support")
                    found=dict(record,rule=encode(reduced),dependencies=[dict(key=j,source=provenance[j]) for j in sorted(row)])
                    new[k]=reduced;known[k]=reduced;provenance[k]="new_affine:"+str(k)
                    bases[signature(src,masses)].add(src)
                    break
            if found is not None:break
        records.append(dict(target=k,trials=trials,proof=found,best=best if found is None else None))
        print("VP05_LOCAL_AFFINE_TARGET",json.dumps(dict(target=k,sector=sector(k),trials=trials,
             verified=found is not None,best_unresolved=None if best is None else best["unresolved"])),flush=True)
        w.j.check_host()
    # An affine map of positive lines and invertible scalar-product coordinates
    # maps every seed in the cone into a polynomial combination in the other
    # cone, without increasing r,s,d. Check both maps on the entire candidate
    # cone before listing a historical evidence transfer.
    bound=link.load_pin(link.BOUND,link.BOUND_SHA)
    historical=[x["sector"] for x in bound["obligations"]
                if x["seed"]=="r8s6d2" and x["historical_local_evidence"]]
    envelope_transfers=[]
    def cone(sec):
        return {k for k in masters if sector(k)&sec==sector(k)}
    def scalar_key(sec):return tuple(int(bool(sec&(1<<i))) for i in range(12))
    for sec in sorted(link.GAPS):
        src=scalar_key(sec);sc=cone(sec);matches=[]
        for destsec in historical:
            dst=scalar_key(destsec);dc=cone(destsec)
            if len(sc)!=len(dc) or signature(src,masses)!=signature(dst,masses):continue
            for mapping,changed,matched in local_maps(src,dst,vectors,masses):
                coords=coordinates(mapping)
                if not all(sp.expand(coords[i]-Y[j])==0 for i,j,sgn in matched):continue
                forward=[(k,numerator_image(k,mapped_base(k,matched),coords,Y,sp)) for k in sorted(sc)]
                if not all(set(row)<=dc for k,row in forward):continue
                inv=inverse_mapping(mapping);icoords=coordinates(inv)
                back=[(j,i,sgn) for i,j,sgn in matched]
                if not all(sp.expand(icoords[j]-Y[i])==0 for i,j,sgn in matched):continue
                reverse=[(k,numerator_image(k,mapped_base(k,back),icoords,Y,sp)) for k in sorted(dc)]
                if not all(set(row)<=sc for k,row in reverse):continue
                matches.append(dict(historical_sector=destsec,mapping=[[str(c) for c in r] for r in mapping],
                   inverse=[[str(c) for c in r] for r in inv],matched_lines=matched,
                   forward=[[k,encode(v)] for k,v in forward],reverse=[[k,encode(v)] for k,v in reverse]))
                break
        envelope_transfers.append(dict(sector=sec,matches=matches,formal_retention=False))
        print("VP05_LOCAL_AFFINE_ENVELOPE",sec,len(matches),flush=True)
        w.j.check_host()
    counts=dict(targets=len(missing),new=len(new),remaining=len(missing-set(new)),
        remaining_by_sector=Counter(map(sector,missing-set(new))),historical_envelope_transfers=sum(bool(x["matches"]) for x in envelope_transfers),formal_s_retention=0)
    w.b.r.check_pins(pins)
    dest=link.ROOT/"vp05_stage5_local_affine_target_review";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,counts=counts,records=records,
        new_rules=[[k,encode(v)] for k,v in sorted(new.items())],envelope_transfers=envelope_transfers,evidence=pins,
        conditional_on_pinned_substitutions=True,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(counts,path=str(result))),flush=True)


if __name__=="__main__":run()
