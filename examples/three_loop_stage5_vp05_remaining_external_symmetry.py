"""Exact scalar-integral transfers under external Gram isometries."""
import itertools
import json
import sqlite3
import subprocess
import sys
import time
from collections import defaultdict
from contextlib import closing
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import sympy as sp
from examples.three_loop_stage5_vp05_remaining_top_batch import (
    SHA as AFFINE_SHA, INTEGRATED_SHA, read_rules, POINTS, sector, geometry,
    F, decode, encode, project, require, file_hash,
)
from examples.three_loop_stage5_vp05_remaining_206_exact_certificate import TARGET
from examples.three_loop_stage5_vp05_remaining_coupled_rank import SHA as CERT_SHA
from examples.three_loop_stage5_vp05_remaining_joint_block import sparse,summarize
from examples.three_loop_stage5_vp05_remaining_residual_exact import (
    AUDIT_SHA,scalar,exact_relations,apply_rules,
)
from examples.three_loop_stage5_vp05_local_affine_target_review import (
    signature,mapped_base,numerator_image,
)
from examples.three_loop_stage5_vp05_205_integrated_review import det3,inverse3
from examples.three_loop_stage5_vp05_205_exact_reduce import ordering,normal_form,verify_prefix
from examples.three_loop_stage5_vp05_203_independent_audit import add_scaled

SHA="22ba41641017481070b977c3aeb92f456fc8b341b036a2c72c1729208cba365c"
STATUS="VP05_REMAINING_EXTERNAL_SYMMETRY_NOT_RETENTION"


def gram_maps(gram):
    """Small integer external transformations, verified symbolically."""
    out=[]
    for a,b,c,d in itertools.product((-1,0,1),repeat=4):
        if abs(a*d-b*c)!=1:continue
        E=sp.Matrix([[a,b],[c,d]])
        if all(sp.expand(v)==0 for v in E*gram*E.T-gram):
            out.append(((a,b),(c,d)))
    return sorted(out)


def external_vector(v,E):
    return tuple(v[:3])+tuple(sum(v[3+h]*E[h][c] for h in range(2)) for c in range(2))


def maps(src,dst,vectors,masses,E):
    """Map source positive lines after the external transformation."""
    sl=[i for i,x in enumerate(src) if x];dl=[i for i,x in enumerate(dst) if x]
    if signature(src,masses)!=signature(dst,masses):return
    sv=[external_vector(v,E) for v in vectors]
    base=next((ids for ids in itertools.combinations(sl,3) if det3([sv[i][:3] for i in ids])),None)
    if base is None:return
    ai=inverse3([sv[i][:3] for i in base])
    options=[[j for j in dl if (str(masses[j]),dst[j])==(str(masses[i]),src[i])] for i in base]
    seen=set()
    for dest in itertools.product(*options):
        if len(set(dest))!=3:continue
        for signs in itertools.product((-1,1),repeat=3):
            b=[tuple(signs[h]*vectors[j][c]-(sv[base[h]][c] if c>=3 else 0) for c in range(5)) for h,j in enumerate(dest)]
            mapping=tuple(tuple(sum(ai[i][h]*b[h][c] for h in range(3)) for c in range(5)) for i in range(3))
            if mapping in seen or abs(det3([r[:3] for r in mapping]))!=1:continue
            seen.add(mapping);used=set();matched=[]
            for i in sl:
                v=sv[i];q=tuple(sum(v[h]*mapping[h][c] for h in range(3))+(v[c] if c>=3 else 0) for c in range(5))
                choices=[j for j in dl if j not in used and (str(masses[i]),src[i])==(str(masses[j]),dst[j]) and
                    (q==vectors[j] or q==tuple(-x for x in vectors[j]))]
                if len(choices)!=1:break
                j=choices[0];used.add(j);matched.append((i,j,1 if q==vectors[j] else -1))
            if len(used)==len(sl)==len(dl):yield mapping,matched


def check_map(src,dst,vectors,masses,gram,E,mapping,matched):
    """Independent direct check of Gram, Jacobian, line powers and momenta."""
    E=tuple(tuple(Fraction(x) for x in r) for r in E)
    mat=sp.Matrix(E)
    require(abs(mat.det())==1 and all(sp.expand(v)==0 for v in mat*gram*mat.T-gram),"External Gram isometry")
    require(len(mapping)==3 and all(len(r)==5 for r in mapping) and abs(det3([r[:3] for r in mapping]))==1,"Loop unit Jacobian")
    require(sorted(i for i,j,s in matched)==[i for i,v in enumerate(src) if v>0] and
            sorted(j for i,j,s in matched)==[j for j,v in enumerate(dst) if v>0],"Positive line bijection")
    for i,j,s in matched:
        require(s in (-1,1) and src[i]==dst[j] and masses[i]==masses[j],"Denominator power/mass")
        v=vectors[i]
        q=tuple(sum(v[h]*mapping[h][c] for h in range(3))+(sum(v[3+h]*E[h][c-3] for h in range(2)) if c>=3 else 0) for c in range(5))
        require(q==tuple(s*x for x in vectors[j]),"Independent momentum substitution")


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
    cp=root/"vp05_stage5_remaining_206_exact_certificate"/"report_1798497390726548000.json"
    cert=link.load_pin(cp,CERT_SHA)
    require(cert["certificate_complete"] and cert["independent_exact_combination_verified"],"206 scope")
    dp=root/"vp05_stage5_remaining_coupled_rank"/"report_1798498247920222400.json"
    diagnostic=link.load_pin(dp,SHA)
    require(diagnostic["status"]=="VP05_REMAINING_COUPLED_RANK_NOT_RETENTION" and diagnostic["both_candidate_only"]==0,"Diagnostic scope")
    ap=root/"vp05_stage5_205_independent_audit"/"report_1798422334043806500.json"
    audit=link.load_pin(ap,AUDIT_SHA)
    rp=root/"vp05_stage5_205_exact_reduce"/"report_1798421883924079400.json"
    reduced=link.load_pin(rp,audit205.SHA)
    require(audit["status"]==audit205.STATUS and audit["verified_pivots"]==audit205.TOTAL and reduced["source_chain"]==audit["source_chain"] and
            audit["reduction_report_sha256"]==audit205.SHA,"Audited pivot provenance")
    pins=dict(cert["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Evidence conflict");pins[p]=h
    for p,h in audit["evidence"].items():pin(p,h)
    for p,h in ((cp,CERT_SHA),(dp,SHA),(ap,AUDIT_SHA),(rp,audit205.SHA),(reduced["checkpoint"],reduced["checkpoint_sha256"])):pin(p,h)
    for x in diagnostic["generated_stages"]:pin(x["path"],x["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    affine=link.load_pin(root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    known=read_rules(link,masters,integrated,affine)
    known.update({tuple(k):decode(v) for k,v in cert["verified_residual_rules"]})
    known[TARGET]=decode(cert["exact_rule"])
    eq={tuple(k):decode(v) for k,v in cert["equivalence_rules"]}
    require(all(set(v)<=masters for v in known.values()) and len(masters)==63 and len(eq)==8,"Known scope")
    require(all(len(v)==1 and next(iter(v.values()))==F.one and not set(v)&set(eq) for v in eq.values()),"Equivalence orientation")
    keys=[tuple(t["target"]) for t in cert["screens"][0]["targets"] if tuple(t["target"])!=TARGET]
    base=[]
    for n,s in enumerate(cert["screens"]):
        require(tuple(s["point"])==POINTS[n] and [tuple(t["target"]) for t in s["targets"] if tuple(t["target"])!=TARGET]==keys,"Sample scope")
        base.append([sparse(t["remainder"],POINTS[n][0]) for t in s["targets"] if tuple(t["target"])!=TARGET])
    residuals={k for rows in base for row in rows for k in row if k not in masters}
    targets=set(keys)|residuals
    require(len(keys)==19 and len(residuals)==13 and not targets&masters,"Compact inventory")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    gram=sp.Matrix([[identity.old.dot(i,j) for j in (3,4)] for i in (3,4)])
    transforms=gram_maps(gram)
    require(((1,1),(0,-1)) in transforms and ((1,0),(0,1)) in transforms,"Expected kinematics")
    print("VP05_EXTERNAL_GRAM",json.dumps(dict(gram=[[str(gram[i,j]) for j in range(2)] for i in range(2)],maps=transforms)),flush=True)
    # Global simultaneous sign reversal is already contained in loop sign maps.
    # Use one representative of the genuinely new external exchange.
    E=((1,1),(0,-1))
    mom=[identity.f.a.momentum(x) for x in props];masses=[x.mass for x in props]
    vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(x) for x in identity.old.MOM]) for v in mom]
    require(all(sp.expand(v-sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)))==0 for v,row in zip(mom,vectors)),"Momentum linearity")
    X=list(identity.old.X);Y=sp.symbols("Y0:12")
    polys=[identity.polynomial(v,m) for v,m in zip(mom,masses)]
    A=sp.Matrix(polys).jacobian(X);require(A.shape==(12,12) and A.det()!=0,"Coordinate basis")
    offsets=sp.Matrix(polys)-A*sp.Matrix(X)
    require(all(not sp.expand(v).has(*X) for v in offsets),"Affine basis")
    xmap=dict(zip(X,A.inv()*(sp.Matrix(Y)-offsets)))
    @lru_cache(maxsize=128)
    def coordinates(mapping):
        sub={identity.old.MOM[i]:sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)) for i,row in enumerate(mapping)}
        sub.update({identity.old.MOM[3+i]:sum(E[i][j]*identity.old.MOM[3+j] for j in range(2)) for i in range(2)})
        out=[]
        for v,m in zip(mom,masses):
            q=sp.expand(identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m).subs(xmap,simultaneous=True))
            require(not q.has(*X) and sp.Poly(q,*Y).total_degree()<=1,"Affine numerator coordinate")
            out.append(q)
        return tuple(out)
    dynamic=geometry(props,jr);a=arithmetic.install(native.native_preflight())
    oldtargets={tuple(t["target"]) for t in reduced["reductions"]}
    order=lru_cache(maxsize=65536)(lambda k:ordering(k,masters,oldtargets))
    direct_proofs={};records=[];relations=[];best=[]
    with closing(sqlite3.connect(Path(reduced["checkpoint"]).resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        require(db.execute("SELECT fp FROM meta").fetchall()==[(reduced["fingerprint"],)],"Audited checkpoint fingerprint")
        done,chain,pivot_index,relcount=verify_prefix(db,reduced["fingerprint"],audit205.TOTAL)
        require(done==len(pivot_index)==audit205.TOTAL and relcount==0 and chain==audit["source_chain"],"Audited pivot chain")
        @lru_cache(maxsize=256)
        def pivot_at(i):
            key,blob,sha=db.execute("SELECT key,blob,sha FROM steps WHERE i=? AND kind='pivot'",(i,)).fetchone()
            k=tuple(json.loads(key));row=unit.unpack(a,blob,sha)
            require(k not in masters and row[k][0]==row[k][1] and all(order(k)<=order(j) for j in row),"Audited pivot structure")
            return row
        @lru_cache(maxsize=4096)
        def direct(k):
            if k in pivot_index:
                used=[]
                def lookup(j):
                    if j in pivot_index:
                        i=pivot_index[j];used.append(i);return pivot_at(i)
                row=normal_form({k:(a.one,a.one)},order,lookup,lambda row,j,pivot:unit.eliminate_step(a,row,j,pivot))
                exact=decode(native.canonical_row(a,row))
                exact=project(exact,lambda j:known.get(j,{j:F.one}))
                if set(exact)<=masters:
                    direct_proofs[k]=dict(kind="audited_205_pivots",indices=sorted(set(used)),rule=encode(exact));return exact
            tag,row=dynamic(k)
            if row is not None and set(row)<=masters:
                direct_proofs[k]=dict(kind=tag,rule=encode(row));return row
            return None
        def norm(k):
            if k in known:return known[k]
            if k in eq:
                j=next(iter(eq[k]))
                return norm(j)
            row=direct(k);return {k:F.one} if row is None else row
        bases=defaultdict(set)
        for k in set(known)|set(pivot_index)|targets|set(eq):bases[signature(scalar(k),masses)].add(scalar(k))
        for k in sorted(targets,key=lambda k:(k not in residuals,sector(k).bit_count(),sector(k),sum(abs(x) for x in k),k)):
            initial=norm(k)
            if set(initial)<=masters:
                known[k]=initial;print("VP05_EXTERNAL_DIRECT",json.dumps(dict(key=k,terms=len(initial))),flush=True);continue
            src=scalar(k);trials=accepted=0;score=None;closest=None
            for dst in sorted(bases[signature(src,masses)]):
                for mapping,matched in maps(src,dst,vectors,masses,E):
                    trials+=1;actual=mapped_base(k,matched)
                    check_map(tuple(max(0,x) for x in k),actual,vectors,masses,gram,E,mapping,matched)
                    coords=coordinates(mapping)
                    require(all(sp.expand(coords[i]-Y[j])==0 for i,j,sgn in matched),"Independent denominator polynomial")
                    image=numerator_image(k,actual,coords,Y,sp)
                    if image=={k:F.one}:continue
                    rr=project(image,norm)
                    if rr=={k:F.one}:continue
                    unknown=set(rr)-masters
                    rec=dict(key=k,external=E,mapping=[[str(c) for c in row] for row in mapping],matched_lines=matched,
                             transformed=encode(image),projected=encode(rr),unknown=sorted(unknown))
                    cost=(len(unknown),len(rr))
                    if score is None or cost<score:score=cost;closest=rec
                    if unknown<=targets:
                        row={k:F.one};add_scaled(row,rr,-F.one)
                        if row:relations.append(row);records.append(rec);accepted+=1
                    if not unknown:known[k]=rr;break
                if k in known:break
            best.append(dict(key=k,trials=trials,accepted=accepted,best=closest))
            print("VP05_EXTERNAL_TARGET",json.dumps(dict(key=k,sector=sector(k),trials=trials,accepted=accepted,direct=k in known,
                 best_unknown=None if score is None else score[0])),flush=True)
            w.j.check_host()
        rows=[project(row,lambda k:known.get(k,{k:F.one})) for row in relations]
        require(all(set(row)<=targets|masters for row in rows),"Small exact equation scope")
        extra,master_relations,piv=exact_relations(rows,masters,targets-set(known))
        rules={k:known[k] for k in targets&set(known)};rules.update(extra)
        require(all(set(v)<=masters for v in rules.values()),"Rule support")
        # Preserve partial relations via exact normal forms, not as master rules.
        def rem(k):
            order2=lambda j:(j in masters,j in (targets-set(known)),-sum(abs(v) for v in j),j)
            return normal_form({k:F.one},order2,piv.get,lambda row,j,p: add_scaled(row,p,-row[j]))
        partial={k:rem(k) for k in residuals-set(rules)}
        partial={k:v for k,v in partial.items() if v!={k:F.one}}
    allrules=dict(partial);allrules.update(rules)
    after,singular=apply_rules(base,keys,masters,allrules)
    # A direct exact target identity supersedes sampled expressions; check its
    # evaluation independently where earlier expression is already candidate-only.
    via=[];sample_conflicts=[]
    for n,pt in enumerate(POINTS):
        rowset=[]
        for i,k in enumerate(keys):
            if k in rules:
                evaluated,errs=apply_rules([[{k:1}],[{k:1}]],[k],masters,rules)
                if not any(x["point"]==n for x in errs):
                    if set(after[n][i])<=masters and after[n][i]!=evaluated[n][0]:
                        sample_conflicts.append(dict(point=n,target=k,previous=sorted(after[n][i].items()),direct=sorted(evaluated[n][0].items())))
                    after[n][i]=evaluated[n][0]
            rowset.append(after[n][i])
        via.append(rowset)
    screens=summarize(via,keys,masters)
    both=sum(all(set(via[n][i])<=masters for n in range(2)) for i in range(len(keys)))
    w.b.r.check_pins(pins);w.j.check_host()
    dest=root/"vp05_stage5_remaining_external_symmetry";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,gram=[[str(gram[i,j]) for j in range(2)] for i in range(2)],external=E,
        direct_proofs=[dict(key=k,**v) for k,v in sorted(direct_proofs.items())],maps=records,best=best,
        relation_rows=[encode(row) for row in rows],pivots=[[k,encode(v)] for k,v in sorted(piv.items())],
        candidate_relations=[encode(row) for row in master_relations],rules=[[k,encode(v)] for k,v in sorted(rules.items())],
        partial_rules=[[k,encode(v)] for k,v in sorted(partial.items())],direct_target_rules=sorted(set(keys)&set(rules)),
        screens=screens,singular=singular,sample_conflicts=sample_conflicts,both_candidate_only=both,evidence=pins,code_sha256=file_hash(__file__),
        independent_audit_passed=False,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(rules=len(rules),residual_rules=len(residuals&set(rules)),direct_target_rules=len(set(keys)&set(rules)),
        partial_rules=len(partial),sample_conflicts=len(sample_conflicts),both_candidate_only=both,points=[{k:v for k,v in s.items() if k!="targets"} for s in screens],path=str(result))),flush=True)


if __name__=="__main__":run()
