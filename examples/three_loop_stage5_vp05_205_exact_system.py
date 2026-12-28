"""Exact scalar equivalence audit and compact sector205 source-system assembly."""
import json
import sys
import subprocess
import time
from collections import Counter
from functools import lru_cache
from pathlib import Path
from examples.three_loop_stage5_vp05_205_top_witness import axpy
from examples.three_loop_stage5_vp05_205_expansion import (
    POINTS, sector, F, mod_value, require, file_hash, project, lower_map, geometry, decode, encode, CANDIDATE,
)

SHA="a0f475adc75f117ae430dbefa9b5b14a0f09cc7a4e89e93bdc647e1bd37c8bbf"
TOP_SHA="dfcebfe68f331c9b90ebc1c7b394825357a9d02926072d1d32efb7c7ea64e836"
STATUS="VP05_205_EXACT_SYSTEM_PREPARED_NOT_PROOF"
SECTORS=(77,141,197,201,204)


def row_from(items):
    result={tuple(k):v for k,v in items}
    require(len(result)==len(items),"Duplicate remainder key")
    return result


def substitute_mod(row,rules,point):
    out={}
    for k,c in row.items():
        rr=rules.get(k,{k:F.one})
        axpy(out,{j:mod_value(v,point) for j,v in rr.items()},c,point[0])
    return out


def assemble(refs,forms,starts,raw,normal,scalar_rules,sec):
    """Regenerate only source references appearing in the saved witnesses."""
    users={}
    accum=[dict(starts[n][t]) for n,t,_ in forms]
    for i,(n,t,f) in enumerate(forms):
        weights=f["weights"]
        require(len({idx for idx,c in weights})==len(weights),"Duplicate witness index")
        for idx,c in weights:
            require(type(idx) is int and 0<=idx<len(refs) and 0<c<POINTS[n][0],"Witness index")
            users.setdefault(idx,[]).append((i,n,c))
    records=[]
    ev=[lru_cache(maxsize=16384)(lambda v,pt=pt:mod_value(v,pt)) for pt in POINTS]
    for i,(idx,uses) in enumerate(sorted(users.items()),1):
        k,ij=refs[idx];k,ij=tuple(k),tuple(ij)
        require(sector(k)==sec,"Witness sector")
        original=raw(k,ij);row=project(original,normal)
        for n in range(2):
            relevant=[(fi,c) for fi,p,c in uses if p==n]
            if not relevant:continue
            q={k:v for k,a in row.items() if (v:=ev[n](a))}
            for fi,c in relevant:axpy(accum[fi],q,-c,POINTS[n][0])
        reduced=project(row,lambda k:scalar_rules.get(k,{k:F.one}))
        records.append(dict(index=idx,seed=k,derivative=ij,raw=encode(original),row=encode(reduced)))
        if i%300==0:print("VP05_205_SYSTEM_PROGRESS",sec,i,len(users),flush=True)
    ends=[[None]*8 for _ in POINTS]
    for (n,t,f),a in zip(forms,accum):
        require(a==row_from(f["remainder"]),"Independent modular witness mismatch")
        require(ends[n][t] is None,"Duplicate form")
        ends[n][t]=a
    require(all(all(x is not None for x in rows) for rows in ends),"Missing form")
    return ends,records


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    from examples import three_loop_stage5_vp05_202203_scalar_invariant as inv
    from examples import three_loop_vp05_residual_identity as identity
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    path=link.ROOT/"vp05_stage5_205_lower_block"/"report_1798420413462500500.json"
    old=link.load_pin(path,SHA)
    top_path=link.ROOT/"vp05_stage5_205_top_witness"/"report_1798410000335972000.json"
    top=link.load_pin(top_path,TOP_SHA)
    pins=dict(old["evidence"]);pins[str(path)]=SHA;pins[str(top_path)]=TOP_SHA
    for x in old["blocks"]:pins[x["path"]]=x["sha256"]
    w.b.r.check_pins(pins)
    require([x["sector"] for x in old["blocks"]]==list(SECTORS),"Block scope")
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    require(len(masters)==63 and CANDIDATE in masters,"Master scope")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    parent=link.load_pin(link.PARENT,link.PARENT_SHA)
    rules={link.key(k):decode(v) for k,v in parent["integrated_rules"]}
    require(all(set(v)<=masters for v in rules.values()),"Parent rule scope")
    final=[[row_from(t["remainder"]) for t in x["targets"]] for x in old["screens"]]
    keys=[[tuple(t["target"]) for t in x["targets"]] for x in old["screens"]]
    require(keys[0]==keys[1] and len(keys[0])==8 and len(set(keys[0]))==8,"Target inventory")
    missing={k for rows in final for row in rows for k in row if k not in masters}
    require(len(missing)==3 and {sector(k) for k in missing}=={77,141,197}
            and all(all(x in (0,1) for x in k) for k in missing),"Residual scalar scope")
    scalar_rules={};proofs=[]
    candidates=[k for k in sorted(masters) if all(x>=0 for x in k)]
    sigs={k:inv.signature(k,props) for k in candidates}
    for k in sorted(missing):
        rk=identity.rank_certificate(k,props)
        sig=inv.signature(k,props);proof=None
        if rk["scaleless_free_loop"]:
            scalar_rules[k]={};proof=dict(kind="scaleless",certificate=rk)
        else:
            for m in candidates:
                if identity.signature(k,props)!=identity.signature(m,props):continue
                match=identity.affine_match(k,m,props,float("inf"))
                if match is not None:
                    scalar_rules[k]={m:F.one};proof=dict(kind="affine",certificate=match);break
            if proof is None:
                for m in candidates:
                    if inv.equivalent(sig,sigs[m]):
                        scalar_rules[k]={m:F.one}
                        proof=dict(kind="scalar_factor_invariant",source=sig,destination=sigs[m]);break
        proofs.append(dict(key=k,signature=sig,proof=proof,
                           rule=encode(scalar_rules[k]) if k in scalar_rules else None))
        print("VP05_205_SCALAR",json.dumps(proofs[-1]),flush=True)
    checks=[]
    for n,pt in enumerate(POINTS):
        rows=[substitute_mod(row,scalar_rules,pt) for row in final[n]]
        rest={k for row in rows for k in row if k not in masters}
        checks.append(dict(point=pt,candidate_only=sum(set(row)<=masters for row in rows),
            residual_by_sector=Counter(map(sector,rest)),targets=[
                dict(target=k,remainder=sorted(row.items())) for k,row in zip(keys[n],rows)]))
    dest=link.ROOT/"vp05_stage5_205_exact_system";dest.mkdir(exist_ok=True)
    def raw(k,ij):
        require(ij in kernel and len(k)==12,"Kernel reference")
        row=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in row.items() if v!=0}
    def save(prefix,payload):
        p=dest/f"{prefix}_{time.time_ns()}.json"
        w.j.cov.save_report(p,payload)
        return p
    current=[[{k:1} for k in keys[n]] for n in range(2)]
    stages=[]
    require(all([tuple(t["target"]) for t in x["targets"]]==keys[n] and tuple(x["point"])==POINTS[n]
                for n,x in enumerate(top["screens"])),"Top witness scope")
    top_forms=[(n,t,f) for n,x in enumerate(top["screens"]) for t,f in enumerate(x["targets"])]
    stage_inputs=[(205,top,top_forms,TOP_SHA)]
    for block in old["blocks"]:
        data=link.load_pin(Path(block["path"]),block["sha256"])
        require(data["summary"]["sector"]==block["sector"],"Block identity")
        stage_inputs.append((block["sector"],data,[(f["point"],f["target"],f) for f in data["forms"]],block["sha256"]))
    for sec,data,forms,h in stage_inputs:
        used={}
        normal=lower_map(masters,rules,geometry(props,jr),used)
        current,records=assemble(data["sources"],forms,current,raw,normal,scalar_rules,sec)
        columns={k for rec in records for k in map(tuple,(x[0] for x in rec["row"]))}
        result=save(f"system{sec}",dict(sector=sec,source_report_sha256=h,
            rows=records,substitutions=[dict(key=k,kind=t,terms=encode(v)) for k,(t,v) in sorted(used.items())],
            scalar_rules=[[k,encode(v)] for k,v in sorted(scalar_rules.items())],evidence=pins))
        stats=dict(sector=sec,rows=len(records),columns=len(columns),
            terms=sum(len(rec["row"]) for rec in records),path=str(result),sha256=file_hash(result))
        stages.append(stats);print("VP05_205_EXACT_SYSTEM_BLOCK",json.dumps(stats),flush=True)
        w.b.r.check_pins(pins);w.j.check_host()
    require(current==final,"Final witness chain mismatch")
    result=save("report",dict(status=STATUS,scalar_proofs=proofs,systems=stages,screens=checks,
        evidence=pins,code_sha256=file_hash(__file__),modular_replay_verified=True,
        exact_reduction_proven=False,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(scalar_rules=len(scalar_rules),rows=sum(s["rows"] for s in stages),
        points=[{k:v for k,v in x.items() if k!="targets"} for x in checks],path=str(result))),flush=True)


if __name__=="__main__":
    run()
