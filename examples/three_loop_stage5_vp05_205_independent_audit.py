"""Independent source replay audit of the exact sector205 construction."""
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path
from contextlib import closing
from functools import lru_cache
from examples.three_loop_stage5_vp05_203_independent_audit import (
    F, decode, encode, project, mod_value, require, digest, file_hash,
)

SHA="79e7704fa8888ae553523017595c67a398b04b4e3b5e669d9c04d25bafeeba8c"
SYSTEM_SHA="3d24b88175f0821a64b3721382f0d89b44384c0bc03165c7ccd83da1a5beee49"
STATUS="VP05_205_INDEPENDENT_EXACT_AUDIT_PASS_NOT_RETENTION"
SECTORS=(77,141,197,201,204,205)
TOTAL=4745


def sector(k):
    return sum(1<<i for i,v in enumerate(k) if v>0)


def order_key(k,masters,targets):
    sec=sector(k)
    return (k in masters,-sec.bit_count(),sec,k in targets,-sum(abs(v) for v in k),k)


def replay_prefix(row,lead,order,previous,subtract):
    """Eliminate only independently certified earlier leading columns."""
    row=dict(row)
    while row:
        k=min(row,key=order)
        if k==lead:
            return row
        p=previous(k)
        require(p is not None,"Uncertified source leading column")
        subtract(row,k,p)
    raise RuntimeError("Source is dependent before claimed pivot")


def exact_zero(row,order,lookup,subtract):
    row=dict(row)
    while row:
        k=min(row,key=order)
        p=lookup(k)
        if p is None:return False
        subtract(row,k,p)
    return True


def verify_affine(item,props,identity):
    sp=identity.sp
    mom=[identity.f.a.momentum(x) for x in props]
    loops=identity.old.MOM[:3]
    cert=item["proof"]["certificate"]
    src=tuple(item["key"]);rule=decode(item["rule"])
    require(len(rule)==1 and next(iter(rule.values()))==F.one,"Scalar rule")
    dst=next(iter(rule))
    require(tuple(cert["source"])==src and tuple(cert["destination"])==dst
            and all(x in (0,1) for x in src+dst),"Scalar certificate keys")
    sl=[x-1 for x in cert["source_lines"]];dl=[x-1 for x in cert["destination_lines"]]
    signs=cert["signs"]
    require(sorted(sl)==identity.positive(src) and sorted(dl)==identity.positive(dst)
            and len(signs)==len(sl)==len(dl) and all(s in (-1,1) for s in signs),"Scalar line mapping")
    mapping=[sp.sympify(x,locals={str(v):v for v in identity.old.MOM}) for x in cert["source_loop_in_destination"]]
    require(len(mapping)==3,"Loop map")
    jac=sp.Matrix(mapping).jacobian(loops)
    require(abs(jac.det())==1 and all(not v.has(*loops) for v in jac),"Affine Jacobian")
    for i,j,s in zip(sl,dl,signs):
        require(props[i].mass==props[j].mass and src[i]==dst[j] and
                sp.expand(mom[i].subs(dict(zip(loops,mapping)),simultaneous=True)-s*mom[j])==0,
                "Scalar momentum identity")
    return src,rule


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    from examples import three_loop_vp05_residual_identity as identity
    from examples import three_loop_stage5_vp05_205_probe as probe
    from examples import three_loop_stage5_vp05_203_uv_exact_unit as unit
    from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as arithmetic
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    w.j.check_host()
    a=arithmetic.install(native.native_preflight())
    path=link.ROOT/"vp05_stage5_205_exact_reduce"/"report_1798421883924079400.json"
    r=link.load_pin(path,SHA)
    system=link.ROOT/"vp05_stage5_205_exact_system"/"report_1798421539104446300.json"
    s=link.load_pin(system,SYSTEM_SHA)
    require(r["done"]==r["total"]==r["pivots"]==TOTAL and r["relations"]==0
            and r["candidate_only"]==8 and r["exact_construction_complete"]
            and not r["independent_audit_passed"],"Reduction scope")
    pins=dict(r["evidence"]);pins[str(path)]=SHA;pins[str(system)]=SYSTEM_SHA
    ck=Path(r["checkpoint"]);pins[str(ck)]=r["checkpoint_sha256"]
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    targets={tuple(t["target"]) for t in r["reductions"]}
    require(len(masters)==63 and len(targets)==8 and not targets&masters,"Target inventory")
    order=lru_cache(maxsize=65536)(lambda k:order_key(k,masters,targets))
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    scalar=dict(verify_affine(item,props,identity) for item in s["scalar_proofs"])
    require(len(scalar)==3 and all(set(v)<=masters for v in scalar.values()),"Exact scalar rules")
    parent=link.load_pin(link.PARENT,link.PARENT_SHA)
    rules={link.key(k):decode(v) for k,v in parent["integrated_rules"]}
    require(all(set(v)<=masters for v in rules.values()),"Parent scope")
    def subtract(row,k,pivot):
        c=row[k]
        require(pivot[k][0]==pivot[k][1],"Nonunit pivot")
        # Independently perform rational subtraction, no production advance/normalize.
        for h,v in pivot.items():
            delta=a.multiply((-c[0],c[1]),v)
            result=a.add(row[h],delta) if h in row else delta
            if result[0]:row[h]=result
            else:row.pop(h,None)
        require(k not in row,"Pivot cancellation")
    def equal_scaled(row,pivot,lead):
        if row.keys()!=pivot.keys():return False
        c,d=row[lead]
        return all(v[0]*d*pivot[k][1]==v[1]*c*pivot[k][0] for k,v in row.items())
    def raw(k,ij):
        require(ij in kernel,"Kernel reference")
        out=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in out.items() if v!=0}
    keys={};done=0;chain=r["fingerprint"];start=time.monotonic()
    with closing(sqlite3.connect(ck.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        require(db.execute("SELECT fp FROM meta").fetchall()==[(r["fingerprint"],)]
                and db.execute("SELECT count(*) FROM steps").fetchone()==(TOTAL,),"Checkpoint identity")
        @lru_cache(maxsize=256)
        def read(i):
            kind,key,blob,sha,c=db.execute("SELECT kind,key,blob,sha,chain FROM steps WHERE i=?",(i,)).fetchone()
            require(kind=="pivot","Expected independent pivot")
            k=tuple(json.loads(key));row=unit.unpack(a,blob,sha)
            require(k not in masters and k in row and row[k][0]==row[k][1]
                    and all(order(k)<=order(j) for j in row),"Pivot structure")
            return k,key,sha,c,row
        def lookup(k):
            return read(keys[k])[-1] if k in keys else None
        for sec in SECTORS:
            info=next(x for x in s["systems"] if x["sector"]==sec)
            data=link.load_pin(Path(info["path"]),info["sha256"])
            require(data["sector"]==sec and len(data["rows"])==info["rows"],"System identity")
            used={};normal=probe.lower_map(masters,rules,probe.geometry(props,jr),used)
            require({tuple(k):decode(v) for k,v in data["scalar_rules"]}==scalar,"Scalar inventory")
            for rec in data["rows"]:
                k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
                require(sector(k)==sec,"Source sector")
                base=raw(k,ij)
                require(base==decode(rec["raw"]),"Raw source regeneration")
                transformed=project(project(base,normal),lambda j:scalar.get(j,{j:F.one}))
                require(transformed==decode(rec["row"]),"Exact substitution replay")
                lead,key_text,sha,c,pivot=read(done)
                require(lead not in keys and digest([chain,done,"pivot",key_text,sha])==c,"Pivot chain")
                remainder=replay_prefix({k:a.native(v) for k,v in transformed.items()},lead,order,lookup,subtract)
                require(equal_scaled(remainder,pivot,lead),"Independent exact pivot mismatch")
                keys[lead]=done;chain=c;done+=1
                if done%100==0 or done==TOTAL:
                    w.j.check_host()
                    print("VP05_205_INDEPENDENT_AUDIT_PROGRESS",json.dumps(dict(done=done,total=TOTAL,
                        sector=sec,elapsed_s=round(time.monotonic()-start,2))),flush=True)
            saved={tuple(x["key"]):(x["kind"],decode(x["terms"])) for x in data["substitutions"]}
            require(saved==used,"Lower substitution inventory")
        require(done==TOTAL and chain==r["source_chain"],"Full source chain")
        audits=[]
        for t in r["reductions"]:
            k=tuple(t["target"]);values=decode(t["remainder"])
            require(set(values)<=masters and k not in values,"Target master scope")
            eq={k:(a.one,a.one),**{j:a.native(-v) for j,v in values.items()}}
            require(exact_zero(eq,order,lookup,subtract),"Exact target identity failure")
            samples=[]
            for screen in s["screens"]:
                pt=tuple(screen["point"])
                expected=next(x for x in screen["targets"] if tuple(x["target"])==k)
                samples.append({j:c for j,v in values.items() if (c:=mod_value(v,pt))}
                               =={tuple(j):c for j,c in expected["remainder"]})
            require(all(samples),"Sample mismatch")
            audits.append(dict(target=k,remainder=t["remainder"],exact_identity=True,samples=samples))
    w.b.r.check_pins(pins);w.j.check_host()
    dest=link.ROOT/"vp05_stage5_205_independent_audit";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,done=done,total=TOTAL,verified_pivots=done,
        exact_targets=len(audits),reductions=audits,scalar_rules=3,source_chain=chain,evidence=pins,
        reduction_report_sha256=SHA,conditional_on_pinned_substitutions=True,
        production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(done=done,total=TOTAL,exact_targets=len(audits),path=str(result))),flush=True)


if __name__=="__main__":
    run()
