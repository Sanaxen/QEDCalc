"""Batch target-oriented upper-sector IBP search for the five remaining sectors."""
import json
import os
import sys
import subprocess
import time
from pathlib import Path
from collections import Counter
from functools import lru_cache
from examples.three_loop_stage5_vp05_205_lower_block import Block,seeds
from examples.three_loop_stage5_vp05_205_top_witness import axpy
from examples.three_loop_stage5_vp05_203_independent_audit import F,decode,encode,project,require,digest,file_hash
from examples.three_loop_stage5_vp05_205_expansion import POINTS,sector,geometry

SHA="fdc12901b51c9dbafa55652406e762ec688a4e26e7a3a82398fc876f1067beb5"
INTEGRATED_SHA="b811b9266f8cf71155c2f7fc090dc95f2a59575e24e7357e8a2fe2abafe4cb22"
STATUS="VP05_REMAINING_TOP_BATCH_NOT_RETENTION"
SECTORS=(206,229,230,237,238)


def bounds(targets,sec):
    n=sec.bit_count()
    d=max(sum(max(x-1,0) for x in k) for k in targets)
    s=max(sum(max(-x,0) for x in k) for k in targets)
    r=n+max(1,d)
    require(r<=8 and s<=6,"Target seed scope")
    return [(r,i) for i in range(s+1)]+[(min(8,r+1),s),
           (min(8,r+1),min(6,s+1))]


def read_rules(link,masters,old,affine):
    from examples.three_loop_stage5_vp05_203_ten_audited_integration import read_rules as ten_rules
    rules={k:{k:F.one} for k in masters}
    def add(k,r):
        k=link.key(k)
        require(set(r)<=masters,"Known rule support")
        if k in masters:require(r=={k:F.one},"Candidate rule")
        rules.setdefault(k,r)
    parent=link.load_pin(link.PARENT,link.PARENT_SHA)
    for k,r in parent["integrated_rules"]:add(k,decode(r))
    ten=link.load_pin(link.TEN,link.TEN_SHA)
    for k,r in ten_rules(ten["conditional_exact_rules"]).items():add(k,r)
    quad=link.load_pin(link.QUAD,link.QUAD_SHA)
    for x in quad["exact_rules"]:add(x["target"],decode(x["row"]))
    for k,r in quad["auxiliary_exact_rules"]:add(k,decode(r))
    saved=link.load_pin(link.SAVED,link.SAVED_SHA)
    for x in saved["results"]:add(x["exponents"],decode(link.load_pin(Path(x["path"]),x["sha256"])["candidate_remainder"]))
    for source in (old["sector205_rules"],affine["new_rules"]):
        for k,r in source:add(k,decode(r))
    return rules


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    p=link.ROOT/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json"
    q=link.ROOT/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json"
    affine=link.load_pin(p,SHA);old=link.load_pin(q,INTEGRATED_SHA)
    pins=dict(affine["evidence"]);pins[str(p)]=SHA;pins[str(q)]=INTEGRATED_SHA
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    groups={s:sorted(tuple(x["target"]) for x in affine["records"] if x["proof"] is None and sector(x["target"])==s) for s in SECTORS}
    require([len(groups[s]) for s in SECTORS]==[1,9,5,4,1] and len(masters)==63,"Target scope")
    known=read_rules(link,masters,old,affine)
    require(not set().union(*map(set,groups.values()))&set(known),"Unexpected direct proof")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    dynamic=geometry(props,jr)
    dest=link.ROOT/"vp05_stage5_remaining_top_batch";dest.mkdir(exist_ok=True)
    fp=digest(dict(input=SHA,code=file_hash(__file__),groups=groups,masters=sorted(masters)))
    index=dest/f"completed_{fp}.json"
    finished=[]
    if index.exists():
        saved=json.loads(index.read_text(encoding="utf-8"))
        require(saved["fingerprint"]==fp and [x["sector"] for x in saved["reports"]]==list(SECTORS[:len(saved["reports"])]),"Index scope")
        finished=saved["reports"]
        w.b.r.check_pins({x["path"]:x["sha256"] for x in finished})
        print("VP05_REMAINING_TOP_RESUME",len(finished),flush=True)
    def raw(k,ij):
        row=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in row.items() if v!=0}
    for sec in SECTORS[len(finished):]:
        targets=set(groups[sec]);engines=[Block(pt,sec,targets,masters) for pt in POINTS]
        used={}
        @lru_cache(None)
        def normal(k):
            if k in known:tag,out="known",known[k]
            elif sector(k)==sec:
                tag,out="upper_identity",{k:F.one}
            else:
                tag,out=dynamic(k)
                if out is None:tag,out="unresolved",{k:F.one}
            used[k]=(tag,out)
            return out
        refs=[];seen=set()
        def add(k):
            if k in seen:return
            seen.add(k)
            for ij in sorted(kernel):
                # Lower terms are restored in the witness replay.
                row=project({j:v for j,v in raw(k,ij).items() if sector(j)==sec},lambda j:known.get(j,{j:F.one}))
                for e in engines:e.insert(row,len(refs))
                refs.append((k,ij))
        def state():
            return [dict(top=sum(set(e.form({k:1})[0])<=masters for k in targets),
                    rank=len(e.piv),ops=e.ops,projected_relations=e.relations) for e in engines]
        def done():return all(x["top"]==len(targets) for x in state())
        for k in sorted(targets):add(k)
        print("VP05_REMAINING_TOP_START",sec,len(targets),json.dumps(state()),flush=True)
        for r,s in dict.fromkeys(bounds(targets,sec)):
            if done():break
            fresh=0
            # Prioritize actual numerator positions, then ordinary seed order.
            axes={i for k in targets for i,v in enumerate(k) if v<0}
            ordered=sorted(seeds(sec,r,s),key=lambda k:(sum(-v for i,v in enumerate(k) if v<0 and i not in axes),
                                                        sum(abs(v) for v in k),k))
            for k in ordered:
                if k in seen:continue
                add(k);fresh+=1
                if fresh%30==0:
                    w.j.check_host()
                    st=state()
                    print("VP05_REMAINING_TOP_PROGRESS",sec,r,s,len(refs),json.dumps(st),flush=True)
                    if all(x["top"]==len(targets) for x in st):break
            print("VP05_REMAINING_TOP_SHELL",sec,r,s,len(refs),json.dumps(state()),flush=True)
        forms=[];users={}
        for n,e in enumerate(engines):
            for k in sorted(targets):
                top,weights=e.form({k:1},True)
                forms.append(dict(point_index=n,target=k,top=sorted(top.items()),
                                  weights=sorted(weights.items()),accum={}))
                for idx,c in weights.items():users.setdefault(idx,[]).append((len(forms)-1,c))
        records=[]
        for i,(idx,uses) in enumerate(sorted(users.items()),1):
            k,ij=refs[idx];original=raw(k,ij);row=project(original,normal)
            records.append(dict(index=idx,seed=k,derivative=ij,raw=encode(original),row=encode(row)))
            for fi,c in uses:
                f=forms[fi];e=engines[f["point_index"]]
                q={k:v for k,a in row.items() if (v:=e.value(a))}
                axpy(f["accum"],q,c,e.p)
            if i%300==0:print("VP05_REMAINING_TOP_REPLAY",sec,i,len(users),flush=True)
        results=[]
        for f in forms:
            e=engines[f["point_index"]];res={f["target"]:1}
            axpy(res,f.pop("accum"),-1,e.p)
            # Lower substitutions may contribute known masters in the top sector.
            top={k:v for k,v in res.items() if sector(k)==sec and k not in masters}
            require(top=={k:v for k,v in f["top"] if k not in masters},"Upper witness replay")
            f["remainder"]=sorted(res.items());f["top_resolved"]=not top
            f["candidate_only"]=set(res)<=masters
        for n,e in enumerate(engines):
            fs=[f for f in forms if f["point_index"]==n]
            lower={k for f in fs for k,v in f["remainder"] if k not in masters and sector(k)!=sec}
            results.append(dict(point=e.point,rank=len(e.piv),top_resolved=sum(f["top_resolved"] for f in fs),
                 candidate_only=sum(f["candidate_only"] for f in fs),lower_residuals_by_sector=Counter(map(sector,lower)),targets=fs))
        w.b.r.check_pins(pins);w.j.check_host()
        result=dest/f"sector{sec}_{time.time_ns()}.json"
        w.j.cov.save_report(result,dict(status=STATUS,sector=sec,targets=sorted(targets),sources=refs,screens=results,
             exact_source_records=records,substitutions=[dict(key=k,kind=t,terms=encode(v)) for k,(t,v) in sorted(used.items())],
             evidence=pins,code_sha256=file_hash(__file__),full_closure_proven=False,promotion_ready=False))
        summary=dict(sector=sec,targets=len(targets),rows=len(refs),support=len(users),
            points=[{k:v for k,v in x.items() if k!="targets"} for x in results],path=str(result),sha256=file_hash(result))
        finished.append(summary)
        tmp=index.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(fingerprint=fp,reports=finished),indent=2),encoding="utf-8")
        os.replace(tmp,index)
        print("VP05_REMAINING_TOP_SECTOR",json.dumps(summary),flush=True)
        normal.cache_clear()
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,sectors=finished,targets=sum(x["targets"] for x in finished),
        evidence=pins,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(sectors=len(finished),targets=sum(x["targets"] for x in finished),path=str(result))),flush=True)


if __name__=="__main__":run()
