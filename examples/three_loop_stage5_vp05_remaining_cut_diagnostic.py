"""Exact-sector projected IBP diagnostic and modular lift; no full proof.

Cut229 query A-B (not the two individual integrals) and cut238 original target.
Use raw IBP equations, not already projected saved rows. Discard strict
subsectors only for the cut echelon; separately replay selected weights on
complete rows and report their lower-sector remainder.
"""
import json
import sys
import time
import subprocess
from pathlib import Path
from functools import lru_cache
from fractions import Fraction
from collections import Counter
import sympy as sp
from examples import three_loop_stage5_vp05_remaining_last_two_novel_frontier as prev
from examples.three_loop_stage5_vp05_remaining_last_two_focused import (
    Focus, require, sector, descendant, F, decode, encode, parse, mod_value, axpy,
    check_map, symmetry_row, file_hash,
)

STATUS="VP05_REMAINING_CUT_DIAGNOSTIC_NOT_RETENTION"
REPORTS={
    237:("report_1798518967152199200.json","f84e8cab47119bf4e23aacb17949ff40ecd59a4bf32f3f7eb016e0fd5039d129"),
    238:("report_1798519869992256500.json","254a797336b74f028145390ba1d460903fbd7b2e58cbc1bbac09b3cbc50b58f7"),
}
CODE="9a210ce000a6213250e26bc68409a605bd8d6388c981ba47973e43332d4728c8"
EXPECTED={229:6,238:5}
MAX_SYM_KEYS=1200


def query(top):
    if top==237:
        a,b=prev.RESIDUALS[237];return 229,{a:1,b:-1}
    if top==238:return 238,{prev.TARGETS[238][0]:1}
    raise ValueError("Unexpected target")


def cut(row,sec):
    require(all(descendant(k,sec) for k in row),"Cut source includes non-subsector")
    return {k:v for k,v in row.items() if sector(k)==sec}


def lift(e,query0,rows,sec):
    expression={k:v%e.p for k,v in query0.items()}
    form,weights=e.form(expression,True)
    full=dict(expression)
    for i,c in weights.items():axpy(full,rows[i],-c,e.p)
    require(cut(full,sec)==form,"Full row lift mismatch")
    return dict(point=e.point,expression=sorted(expression.items()),cut_remainder=sorted(form.items()),
                lower_remainder=sorted((k,c) for k,c in full.items() if sector(k)!=sec),
                weights=sorted(weights.items()),candidate_only_cut=set(form)<=e.masters,
                full_source_replay=True)


def verify_receipt(r,top):
    require(r["status"]==prev.STATUS and r["sector"]==top and r["code_sha256"]==CODE and
            r["novel_seed_count"]==240 and not r["clean_generic_screen"] and
            r["both_candidate_only"]==0 and r["candidate_relations"]==[0,0] and
            r["singular_source_indices"]==[[],[]] and not r["full_closure_proven"] and
            not r["production_inserted"],"Latest frontier receipt")
    require(tuple(tuple(x["point"]) for x in r["screens"])==prev.POINTS and
            tuple(map(tuple,r["targets"]))==prev.TARGETS[top],"Frontier scope")
    require(len(r["generated_stages"])==6 and
            sum(x["seed_count"] for x in r["generated_stages"])==240 and
            all(r["evidence"].get(x["path"])==x["sha256"] for x in r["generated_stages"]),
            "Novel stages")
    if top==237:
        require(len(r["linear_witnesses"])==2 and
                all(not x["candidate_only"] and not x["weights"] and x["remainder"]==x["expression"]
                    for x in r["linear_witnesses"]),"Difference remains free")
    else:
        require(all(not x["candidate_only"] and not x["weights"] for x in r["witnesses"]
                    if tuple(x["target"])==prev.TARGETS[top][0]),"238 target remains free")


def run(top):
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_vp05_residual_identity as identity
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    root=link.ROOT;sec,expression=query(top)
    name,sha=REPORTS[top];rp=root/"vp05_stage5_remaining_last_two_novel_frontier"/name
    report=link.load_pin(rp,sha);verify_receipt(report,top)
    pins=dict(report["evidence"])
    def pin(path,h):
        path=str(path);require(path not in pins or pins[path]==h,"Conflicting input pin");pins[path]=h
    pin(rp,sha)
    priorname,priorhash=prev.PREVIOUS_REPORTS[top]
    pp=root/"vp05_stage5_remaining_last_two_focused"/priorname
    prior=link.load_pin(pp,priorhash);pin(pp,priorhash)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    require(len(masters)==63,"Full candidate manifest")
    pin(link.MANIFEST,link.MANIFEST_SHA)
    prev.validate_prior(prior,top,masters)
    cutmasters={k for k in masters if sector(k)==sec}
    require(len(cutmasters)==EXPECTED[sec] and not set(expression)&masters,"Exact sector candidate scope")
    tp=root/"vp05_stage5_remaining_top_batch"/"report_1798470530689013400.json"
    jp=root/"vp05_stage5_remaining_joint_block"/"report_1798495216241980000.json"
    dp=root/"vp05_stage5_remaining_coupled_rank"/"report_1798498247920222400.json"
    tr=link.load_pin(tp,prev.TOP_SHA);jr=link.load_pin(jp,prev.JOINT_SHA);dr=link.load_pin(dp,prev.COUPLED_SHA)
    for p,h in ((tp,prev.TOP_SHA),(jp,prev.JOINT_SHA),(dp,prev.COUPLED_SHA)):pin(p,h)
    inventories=[(x,"exact_source_records") for x in tr["sectors"]+jr["blocks"]]
    inventories += [(x,"records") for x in dr["generated_stages"]+prior["generated_stages"]+report["generated_stages"]]
    inventories=[(x,field) for x,field in inventories if x["sector"]==sec]
    for item,field in inventories:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    engines=[Focus(pt,cutmasters,set(expression)) for pt in prev.POINTS]
    refs=[];fullrows=[[],[]];seen=set();keys=set(expression)|cutmasters;singular=[[],[]]
    coefficient=lru_cache(maxsize=32768)(parse)
    @lru_cache(maxsize=65536)
    def ev(n,c):return mod_value(c,prev.POINTS[n])
    def insert(items,ref):
        raw=decode(items);cut(raw,sec)
        keys.update(k for k in raw if sector(k)==sec)
        idx=len(refs);refs.append(dict(index=idx,**ref))
        for n,e in enumerate(engines):
            try:
                row={k:c0 for k,c in raw.items() if (c0:=ev(n,c))}
            except (RuntimeError,ValueError) as exc:
                if not (str(exc)=="Singular source denominator at rank point" or
                        isinstance(exc,ValueError) and "not invertible" in str(exc)):raise
                singular[n].append(idx);row={}
            fullrows[n].append(row);e.insert(cut(row,sec),idx)
    def state(label):
        rec=[]
        for n,e in enumerate(engines):
            f,_=e.form({k:c%e.p for k,c in expression.items()})
            rec.append(dict(point=e.point,rank=len(e.piv),candidate_only_cut=set(f)<=cutmasters,
                            remainder=len(set(f)-cutmasters),candidate_relations=e.relations))
        print(label,json.dumps(dict(top=top,cut_sector=sec,rows=len(refs),points=rec)),flush=True)
        return all(x["candidate_only_cut"] and not x["candidate_relations"] for x in rec) and not any(singular)
    # Every source uses the genuine raw IBP, before any historic lower-rule substitution.
    for item,field in inventories:
        data=link.load_pin(Path(item["path"]),item["sha256"])
        for count,rec in enumerate(data[field],1):
            k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
            require(sector(k)==sec,"Exact source seed")
            if (k,ij) in seen:continue
            seen.add((k,ij))
            insert(rec["raw"],dict(kind="raw_ibp",seed=k,derivative=ij,source_path=item["path"],
                                 source_sha256=item["sha256"],source_index=rec["index"],source_field=field))
            if count%300==0:w.j.check_host()
        state("VP05_CUT_IBP_REUSE");w.j.check_host()
    # Previous independently audited exact sector229 rules are legitimate full identities.
    if sec==229:
        p229=root/"vp05_stage5_remaining_229_final_exact_certificate"/"report_1798505508800965100.json"
        rec=link.load_pin(p229,prev.FINAL229_SHA);pin(p229,prev.FINAL229_SHA)
        expected={tuple(x["target"]) for x in rec["results"]}
        rules=prev.checked_rules(rec,masters,expected)
        for item in rec["proof_artifacts"]:pin(item["path"],item["sha256"])
        for k,r in sorted(rules.items()):
            if sector(k)!=sec or not all(descendant(j,sec) for j in r):continue
            row={k:F.one};prev.add_scaled(row,r,-F.one)
            insert(encode(row),dict(kind="audited_exact_rule",receipt=str(p229),
                                  receipt_sha256=prev.FINAL229_SHA,target=k,row=encode(row)))
        state("VP05_CUT_EXACT_RULES")
    # Verify stored self-maps against the actual canonical momentum basis.
    # Use full, unprojected exact symmetry equations for both cut and lift.
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    mom=[identity.f.a.momentum(x) for x in props];masses=[x.mass for x in props]
    vectors=[tuple(Fraction(int(c.p),int(c.q)) for c in [v.coeff(y) for y in identity.old.MOM]) for v in mom]
    gram=sp.Matrix([[identity.old.dot(i,j) for j in (3,4)] for i in (3,4)])
    X=list(identity.old.X);Y=sp.symbols("Y0:12")
    polys=[identity.polynomial(v,m) for v,m in zip(mom,masses)]
    A=sp.Matrix(polys).jacobian(X);require(A.shape==(12,12) and A.det()!=0,"Coordinate basis")
    xmap=dict(zip(X,A.inv()*(sp.Matrix(Y)-(sp.Matrix(polys)-A*sp.Matrix(X)))))
    checked=[];done=set()
    if not state("VP05_CUT_BEFORE_SYMMETRY") and not any(e.relations for e in engines) and not any(singular):
        for t in report["transforms"]:
            if t["sector"]!=sec:continue
            E=tuple(map(tuple,t["external"]));mapping=tuple(tuple(Fraction(c) for c in v) for v in t["mapping"])
            scalar=tuple(int(bool(sec&1<<i)) for i in range(12));matched=t["matched_lines"]
            check_map(scalar,scalar,vectors,masses,gram,E,mapping,matched)
            T=sp.Matrix(mapping).col_join(sp.zeros(2,3).row_join(sp.Matrix(E)))
            sub={k:sum(T[i,j]*v for j,v in enumerate(identity.old.MOM)) for i,k in enumerate(identity.old.MOM)}
            coords=tuple(sp.expand(identity.polynomial(sp.expand(v.subs(sub,simultaneous=True)),m).subs(xmap,simultaneous=True)) for v,m in zip(mom,masses))
            require([str(c) for c in coords]==t["coordinate_polynomials"],"Coordinate replay")
            if coords in done:continue
            done.add(coords);mi=len(checked);checked.append(t)
            snapshot=sorted((k for k in keys if sum(max(-v,0) for v in k)<=5),
                            key=lambda k:(k not in expression,sum(abs(v) for v in k),k))
            for count,k in enumerate(snapshot[:MAX_SYM_KEYS],1):
                img,row=symmetry_row(k,matched,coords,Y)
                if row:insert(encode(row),dict(kind="self_symmetry",map_index=mi,key=k,row=encode(row),transformed=encode(img)))
                if count%100==0:w.j.check_host()
            if state("VP05_CUT_SYMMETRY") or any(e.relations for e in engines) or any(singular):break
    witnesses=[];used=set()
    for n,e in enumerate(engines):
        rec=lift(e,expression,fullrows[n],sec)
        used.update(i for i,c in rec["weights"]);witnesses.append(rec)
        for ex in e.relation_examples:
            weights=e.expand({i:(-c)%e.p for i,c in ex["deps"]});weights[ex["index"]]=1
            full={}
            for i,c in weights.items():axpy(full,fullrows[n][i],c,e.p)
            require(cut(full,sec)==dict(ex["row"]),"Candidate relation lift")
            used.update(weights)
            rec.setdefault("candidate_relation_examples",[]).append(dict(weights=sorted(weights.items()),full_row=sorted(full.items())))
    w.b.r.check_pins(pins);w.j.check_host()
    dest=root/"vp05_stage5_remaining_cut_diagnostic";dest.mkdir(exist_ok=True)
    path=dest/f"report_{time.time_ns()}.json"
    payload=dict(status=STATUS,top=top,cut_sector=sec,cut_masters=sorted(cutmasters),
                 row_count=len(refs),rank=[len(e.piv) for e in engines],transforms=checked,
                 sources=[refs[i] for i in sorted(used)],witnesses=witnesses,
                 candidate_relations=[e.relations for e in engines],singular_source_indices=singular,
                 prior_report=str(rp),prior_sha256=sha,code_sha256=file_hash(__file__),evidence=pins,
                 production_inserted=False,full_closure_proven=False,promotion_ready=False)
    w.j.cov.save_report(path,payload)
    print(STATUS,json.dumps(dict(top=top,cut_sector=sec,rank=payload["rank"],
        cut_candidate_only=[x["candidate_only_cut"] for x in witnesses],
        cut_residual=[len(x["cut_remainder"]) for x in witnesses],
        lower_residual=[len(x["lower_remainder"]) for x in witnesses],
        candidate_relations=payload["candidate_relations"],singular=[len(s) for s in singular],path=str(path))),flush=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--sector",type=int,choices=(237,238))
    args=parser.parse_args()
    for top in (args.sector,) if args.sector else (237,238):run(top)
