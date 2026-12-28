"""Reuse audited exact pivots and affine identities on the small joint residual."""
import json
import sqlite3
import sys
import time
import subprocess
from pathlib import Path
from contextlib import closing
from collections import Counter,defaultdict
from fractions import Fraction
from functools import lru_cache
from examples.three_loop_stage5_vp05_remaining_joint_block import sparse,summarize
from examples.three_loop_stage5_vp05_remaining_top_batch import (
    SHA as AFFINE_SHA, INTEGRATED_SHA, read_rules, POINTS, sector, geometry,
    F, decode, encode, project, require, file_hash,
)
from examples.three_loop_stage5_vp05_203_independent_audit import add_scaled,mod_value
from examples.three_loop_stage5_vp05_local_affine_target_review import (
    signature,local_maps,mapped_base,numerator_image,
)
from examples.three_loop_stage5_vp05_205_exact_reduce import ordering,normal_form,verify_prefix

SHA="8c61247c3a0a592060b67bc09b0ecb10bd27b5a87f7e620031937515f43a28f0"
AUDIT_SHA="4f155ac527e71819e14f872b0437c65ac03f80eb334caef87d053c9d8f12efdb"
STATUS="VP05_REMAINING_RESIDUAL_EXACT_RULES_NOT_RETENTION"


def scalar(k):return tuple(int(x>0) for x in k)


def exact_relations(rows,masters,targets):
    """Eliminate unknown columns, never pivot on a protected master."""
    piv={};relations=[]
    order=lambda k:(k in masters,k in targets,-sum(abs(v) for v in k),k)
    def elim(row,k,pivot):add_scaled(row,pivot,-row[k])
    for raw in rows:
        row=dict(raw)
        while row:
            k=min(row,key=order)
            if k in masters:
                relations.append(row);break
            if k in piv:elim(row,k,piv[k])
            else:
                v=row[k];piv[k]={j:c/v for j,c in row.items()};break
    result={}
    for k in sorted(targets):
        row=normal_form({k:F.one},order,piv.get,elim)
        if set(row)<=masters:result[k]=row
    return result,relations,piv


def apply_rules(base,keys,masters,rules):
    out=[];singular=[]
    for n,rows in enumerate(base):
        pt=POINTS[n];p=pt[0];screen=[]
        for t,row in enumerate(rows):
            res={}
            for k,c in row.items():
                rr=rules.get(k,{k:F.one})
                try:vals={j:mod_value(v,pt) for j,v in rr.items()}
                except (RuntimeError,ValueError,ZeroDivisionError):
                    singular.append(dict(point=n,target=keys[t],key=k));vals={k:1}
                for j,v in vals.items():
                    q=(res.get(j,0)+c*v)%p
                    if q:res[j]=q
                    else:res.pop(j,None)
            screen.append(res)
        out.append(screen)
    return out,singular


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    from examples import three_loop_vp05_residual_identity as identity
    from examples import three_loop_stage5_vp05_203_uv_exact_unit as unit
    from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as arithmetic
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native
    from examples import three_loop_stage5_vp05_205_independent_audit as audit205
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    root=link.ROOT
    path=root/"vp05_stage5_remaining_joint_block"/"report_1798495216241980000.json"
    old=link.load_pin(path,SHA)
    require(old["status"]=="VP05_REMAINING_JOINT_BLOCK_NOT_RETENTION" and len(old["blocks"])==35,"Joint scope")
    ap=root/"vp05_stage5_205_independent_audit"/"report_1798422334043806500.json"
    audit=link.load_pin(ap,AUDIT_SHA)
    require(audit["status"]==audit205.STATUS and audit["verified_pivots"]==audit205.TOTAL and audit["exact_targets"]==8,"Audit scope")
    rp=root/"vp05_stage5_205_exact_reduce"/"report_1798421883924079400.json"
    reduced=link.load_pin(rp,audit205.SHA)
    require(reduced["source_chain"]==audit["source_chain"] and audit["reduction_report_sha256"]==audit205.SHA,"Audit chain")
    system_path=root/"vp05_stage5_205_exact_system"/"report_1798421539104446300.json"
    system=link.load_pin(system_path,audit205.SYSTEM_SHA)
    pins=dict(old["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Pin conflict");pins[p]=h
    for p,h in audit["evidence"].items():pin(p,h)
    for p,h in ((path,SHA),(ap,AUDIT_SHA),(rp,audit205.SHA),(system_path,audit205.SYSTEM_SHA),(reduced["checkpoint"],reduced["checkpoint_sha256"])):
        pin(p,h)
    for b in old["blocks"]:pin(b["path"],b["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    affine=link.load_pin(root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    known=read_rules(link,masters,integrated,affine)
    keys=[tuple(x["target"]) for x in old["screens"][0]["targets"]];base=[]
    for n,s in enumerate(old["screens"]):
        require(tuple(s["point"])==POINTS[n] and [tuple(t["target"]) for t in s["targets"]]==keys,"Joint point")
        base.append([sparse(t["remainder"],POINTS[n][0]) for t in s["targets"]])
    sets=[{k for row in rows for k in row if k not in masters} for rows in base]
    require(len(masters)==63 and len(set(keys))==20 and list(map(len,sets))==[26,24],"Residual inventory")
    missing=set.union(*sets)
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    scalar_rules=dict(audit205.verify_affine(item,props,identity) for item in system["scalar_proofs"])
    require(len(scalar_rules)==3 and all(set(v)<=masters for v in scalar_rules.values()),"Audited scalar scope")
    known.update(scalar_rules)
    dynamic=geometry(props,jr)
    a=arithmetic.install(native.native_preflight())
    oldtargets={tuple(t["target"]) for t in reduced["reductions"]}
    order=lru_cache(maxsize=65536)(lambda k:ordering(k,masters,oldtargets))
    proofs={};relations=[];map_records=[];best=[]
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
            if k in known:return known[k]
            if k in pivot_index:
                used=[]
                def lookup(j):
                    if j in pivot_index:
                        i=pivot_index[j];used.append(i);return pivot_at(i)
                row=normal_form({k:(a.one,a.one)},order,lookup,lambda row,j,pivot:unit.eliminate_step(a,row,j,pivot))
                exact=decode(native.canonical_row(a,row))
                exact=project(exact,lambda j:known.get(j,{j:F.one}))
                if set(exact)<=masters:
                    proofs[k]=dict(kind="audited_205_pivots",indices=sorted(set(used)),rule=encode(exact))
                    return exact
            tag,row=dynamic(k)
            if row is not None and set(row)<=masters:
                proofs[k]=dict(kind=tag,rule=encode(row));return row
            return None
        def norm(k):
            if k in known:return known[k]
            row=direct(k)
            return {k:F.one} if row is None else row
        # Affine maps are enumerated on unweighted denominator sets; actual
        # positive powers are transported by the line bijection.
        sp=identity.sp;mom=[identity.f.a.momentum(x) for x in props];masses=[x.mass for x in props]
        vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(x) for x in identity.old.MOM]) for v in mom]
        require(all(sp.expand(v-sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)))==0 for v,row in zip(mom,vectors)),"Momentum linearity")
        X=list(identity.old.X);Y=sp.symbols("Y0:12")
        polys=[identity.polynomial(v,m) for v,m in zip(mom,masses)]
        A=sp.Matrix(polys).jacobian(X);require(A.shape==(12,12) and A.det()!=0,"Coordinate basis")
        offsets=sp.Matrix(polys)-A*sp.Matrix(X)
        require(all(not sp.expand(v).has(*X) for v in offsets),"Affine coordinates")
        xmap=dict(zip(X,A.inv()*(sp.Matrix(Y)-offsets)))
        @lru_cache(maxsize=128)
        def coordinates(mapping):
            sub={identity.old.MOM[i]:sum(sp.Rational(c.numerator,c.denominator)*x for c,x in zip(row,identity.old.MOM)) for i,row in enumerate(mapping)}
            out=[]
            for v,m in zip(mom,masses):
                q=sp.expand(identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m).subs(xmap,simultaneous=True))
                require(not q.has(*X) and sp.Poly(q,*Y).total_degree()<=1,"Affine numerator coordinate")
                out.append(q)
            return tuple(out)
        bases=defaultdict(set)
        for k in set(known)|set(pivot_index)|missing:bases[signature(scalar(k),masses)].add(scalar(k))
        for k in sorted(missing,key=lambda j:(sector(j).bit_count(),sector(j),sum(abs(x) for x in j),j)):
            r=norm(k)
            if set(r)<=masters:
                known[k]=r;print("VP05_RESIDUAL_DIRECT",json.dumps(dict(key=k,terms=len(r))),flush=True);continue
            src=scalar(k);trials=0;accepted=0;score=None;closest=None
            for dst in sorted(bases[signature(src,masses)]):
                for mapping,_,matched in local_maps(src,dst,vectors,masses):
                    trials+=1
                    coords=coordinates(mapping)
                    require(all(sp.expand(coords[i]-Y[j])==0 for i,j,sgn in matched),"Denominator map")
                    transformed=numerator_image(k,mapped_base(k,matched),coords,Y,sp)
                    if transformed=={k:F.one}:continue
                    rr=project(transformed,norm)
                    if rr=={k:F.one}:continue
                    unknown=set(rr)-masters
                    rec=dict(key=k,mapping=[[str(c) for c in row] for row in mapping],matched_lines=matched,
                             transformed=encode(transformed),projected=encode(rr),unknown=sorted(unknown))
                    cost=(len(unknown),len(rr))
                    if score is None or cost<score:score=cost;closest=rec
                    if unknown<=missing:
                        row={k:F.one};add_scaled(row,rr,-F.one)
                        if row:
                            relations.append(row);map_records.append(rec);accepted+=1
                    if not unknown:
                        known[k]=rr;break
                if k in known:break
            best.append(dict(key=k,trials=trials,accepted=accepted,best=closest))
            print("VP05_RESIDUAL_AFFINE",json.dumps(dict(key=k,trials=trials,accepted=accepted,direct=k in known,best_unknown=None if score is None else score[0])),flush=True)
            w.j.check_host()
        # Use only relations with remaining columns in the small residual set.
        rows=[project(row,lambda k:known.get(k,{k:F.one})) for row in relations]
        require(all(set(row)<=missing|masters for row in rows),"Residual equation scope")
        extra,master_relations,piv=exact_relations(rows,masters,missing-set(known))
        rules={k:known[k] for k in missing&set(known)};rules.update(extra)
        require(all(set(row)<=masters for row in rules.values()),"Exact rule support")
    after,singular=apply_rules(base,keys,masters,rules)
    screens=summarize(after,keys,masters)
    both=sum(all(set(after[n][i])<=masters for n in range(2)) for i in range(len(keys)))
    w.b.r.check_pins(pins);w.j.check_host()
    dest=root/"vp05_stage5_remaining_residual_exact";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,initial_unknowns=sorted(missing),direct_proofs=[dict(key=k,**v) for k,v in sorted(proofs.items())],
        scalar_rules=[[k,encode(v)] for k,v in sorted(scalar_rules.items())],
        maps=map_records,best=best,relation_rows=[encode(row) for row in rows],pivots=[[k,encode(v)] for k,v in sorted(piv.items())],
        candidate_relations=[encode(row) for row in master_relations],rules=[[k,encode(v)] for k,v in sorted(rules.items())],
        screens=screens,singular=singular,both_candidate_only=both,evidence=pins,
        independent_audit_passed=False,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(initial_unknowns=len(missing),rules=len(rules),both_candidate_only=both,
        points=[{k:v for k,v in s.items() if k!="targets"} for s in screens],path=str(result))),flush=True)


if __name__=="__main__":run()
