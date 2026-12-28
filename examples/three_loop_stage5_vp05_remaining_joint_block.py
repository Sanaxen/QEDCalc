"""Joint modular source-witness continuation of all twenty remaining VP05 targets."""
import json
import os
import sys
import time
import subprocess
from pathlib import Path
from collections import Counter
from functools import lru_cache
from examples.three_loop_stage5_vp05_remaining_top_batch import (
    SHA as AFFINE_SHA, INTEGRATED_SHA, STATUS as TOP_STATUS, SECTORS, read_rules,
    Block, seeds, axpy, F, decode, encode, project, require, digest, file_hash,
    POINTS, sector, geometry,
)

SHA="0707d546074327cc0c8091878d2940c0e7ad5d491bf13c5dc1f80dc9c038eea2"
STATUS="VP05_REMAINING_JOINT_BLOCK_NOT_RETENTION"
# Limit the seed inventory, not the running time. Unresolved expressions survive.
MAX_NEW_SEEDS=1000


def modular(row,e):
    return {k:q for k,v in row.items() if (q:=e.value(v))}


def sparse(items,p):
    row={tuple(k):v for k,v in items}
    require(len(row)==len(items) and all(len(k)==12 and 0<v<p for k,v in row.items()),"Sparse row")
    return row


def next_sector(base,masters,finished):
    rest={sector(k) for rows in base for row in rows for k in row if k not in masters}
    todo=rest-set(finished)
    return max(todo,key=lambda s:(s.bit_count(),s)) if todo else None


def seed_plan(sec,targets):
    """Inspect the actual remaining integrals first; then a small local shell."""
    n=sec.bit_count()
    order=lambda k:(sum(abs(x) for x in k),k)
    seen=set()
    for k in sorted(targets,key=order):
        if sum(max(x,0) for x in k)<=9 and sum(max(-x,0) for x in k)<=7:
            seen.add(k);yield k
    d=max(sum(max(x-1,0) for x in k) for k in targets)
    s=max(sum(max(-x,0) for x in k) for k in targets)
    axes={i for k in targets for i,v in enumerate(k) if v<0}
    # For hard six-line sectors do not repeat the large previous rectangular shells.
    shells=((n+1,min(s,2)),(min(n+2,9),min(max(s,1),3)))
    for r,z in dict.fromkeys(shells):
        for k in sorted(seeds(sec,r,z),key=lambda k:(sum(-v for i,v in enumerate(k) if v<0 and i not in axes),order(k))):
            if k not in seen:
                seen.add(k);yield k


def upper_overlap(base,keys,masters):
    return sorted(k for i,k in enumerate(keys) if all(not any(sector(j)==sector(k) for j in set(base[n][i])-masters) for n in range(2)))


def summarize(base,keys,masters):
    screens=[]
    for n,rows in enumerate(base):
        free={k for row in rows for k in row if k not in masters}
        screens.append(dict(point=POINTS[n],candidate_only=sum(set(row)<=masters for row in rows),
             top_resolved=sum(not any(sector(j)==sector(k) for j in set(row)-masters) for k,row in zip(keys,rows)),
             residual_by_sector=Counter(map(sector,free)),
             targets=[dict(target=k,remainder=sorted(row.items()),candidate_only=set(row)<=masters) for k,row in zip(keys,rows)]))
    return screens


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    source=link.ROOT/"vp05_stage5_remaining_top_batch"/"report_1798470530689013400.json"
    old=link.load_pin(source,SHA)
    require(old["status"]==TOP_STATUS and old["targets"]==20 and
            [x["sector"] for x in old["sectors"]]==list(SECTORS),"Input scope")
    pins=dict(old["evidence"]);pins[str(source)]=SHA
    for x in old["sectors"]:pins[x["path"]]=x["sha256"]
    w.b.r.check_pins(pins)
    affine=link.load_pin(link.ROOT/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(link.ROOT/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    known=read_rules(link,masters,integrated,affine)
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    dynamic=geometry(props,jr)
    keys=[];base=[[],[]];reuse={}
    for x in old["sectors"]:
        data=link.load_pin(Path(x["path"]),x["sha256"])
        sec=x["sector"];targets=[tuple(k) for k in data["targets"]]
        require(data["status"]==TOP_STATUS and data["sector"]==sec and len(targets)==x["targets"],"Sector scope")
        keys+=targets
        reuse[sec]=data["exact_source_records"]
        for n,screen in enumerate(data["screens"]):
            require(tuple(screen["point"])==POINTS[n] and [tuple(f["target"]) for f in screen["targets"]]==targets,"Point scope")
            base[n].extend(sparse(f["remainder"],POINTS[n][0]) for f in screen["targets"])
    require(len(set(keys))==20 and len(masters)==63 and not set(keys)&masters and all(len(r)==20 for r in base),"Inventory")
    initial_upper=upper_overlap(base,keys,masters)
    print("VP05_JOINT_INITIAL_UPPER",json.dumps(dict(both=len(initial_upper),by_sector=Counter(map(sector,initial_upper)))),flush=True)
    dest=link.ROOT/"vp05_stage5_remaining_joint_block";dest.mkdir(exist_ok=True)
    fp=digest(dict(source=SHA,code=file_hash(__file__),keys=keys))
    index=dest/f"completed_{fp}.json"
    finished=[]
    if index.exists():
        saved=json.loads(index.read_text(encoding="utf-8"))
        require(saved["fingerprint"]==fp,"Checkpoint fingerprint")
        finished=saved["blocks"]
        order=[(x["sector"].bit_count(),x["sector"]) for x in finished]
        require(order==sorted(set(order),reverse=True),"Checkpoint order")
        w.b.r.check_pins({x["path"]:x["sha256"] for x in finished})
        if finished:
            last=finished[-1];data=link.load_pin(Path(last["path"]),last["sha256"])
            require(data["status"]==STATUS and data["evidence"]==pins and data["code_sha256"]==file_hash(__file__),"Checkpoint scope")
            for n,screen in enumerate(data["screens"]):
                require(tuple(screen["point"])==POINTS[n] and [tuple(f["target"]) for f in screen["targets"]]==keys,"Resume inventory")
                base[n]=[sparse(f["remainder"],POINTS[n][0]) for f in screen["targets"]]
        print("VP05_JOINT_RESUME",len(finished),flush=True)
    def raw(k,ij):
        row=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in row.items() if v!=0}
    while (sec:=next_sector(base,masters,[x["sector"] for x in finished])) is not None:
        targets={k for rows in base for row in rows for k in row if sector(k)==sec and k not in masters}
        engines=[Block(pt,sec,targets,masters) for pt in POINTS]
        used={};refs=[];seen=set()
        @lru_cache(None)
        def normal(k):
            if k in known:tag,out="known",known[k]
            elif sector(k)==sec:tag,out="identity",{k:F.one}
            else:
                tag,out=dynamic(k)
                if out is None:tag,out="unresolved",{k:F.one}
            require(all(j in masters or sector(j)&sector(k)==sector(j) for j in out),"Non-triangular substitution")
            used[k]=(tag,out)
            return out
        def add(k,ij,expected=None):
            if (k,ij) in seen:return
            require(sector(k)==sec and ij in kernel,"Seed scope")
            seen.add((k,ij))
            original=raw(k,ij)
            require(all(sector(j)&sec==sector(j) for j in original),"IBP sector scope")
            if expected is not None:require(original==decode(expected),"Reused source mismatch")
            row=project({j:v for j,v in original.items() if sector(j)==sec},lambda j:known.get(j,{j:F.one}))
            for e in engines:e.insert(row,len(refs))
            refs.append((k,ij))
        def stats():
            return [dict(rank=len(e.piv),ops=e.ops,relations=e.relations,
                         residual=len({k for row in base[n] for k in e.form(row)[0] if k not in masters}))
                    for n,e in enumerate(engines)]
        print("VP05_JOINT_START",sec,len(targets),flush=True)
        for item in reuse.get(sec,[]):
            add(tuple(item["seed"]),tuple(item["derivative"]),item["raw"])
        state=stats()
        # Same-sector source rows shared across all twenty expressions.
        for i,k in enumerate(seed_plan(sec,targets),1):
            if i>MAX_NEW_SEEDS or all(x["residual"]==0 for x in state):break
            for ij in sorted(kernel):add(k,ij)
            if i%30==0:
                w.j.check_host();state=stats()
                print("VP05_JOINT_PROGRESS",sec,i,len(refs),json.dumps(state),flush=True)
        state=stats()
        forms=[];users={}
        for n,e in enumerate(engines):
            for t,row in enumerate(base[n]):
                top,weights=e.form(row,True)
                forms.append(dict(point=n,target=t,top=sorted(top.items()),weights=sorted(weights.items()),total={}))
                for idx,c in weights.items():users.setdefault(idx,[]).append((len(forms)-1,c))
        records=[]
        for idx,uses in sorted(users.items()):
            k,ij=refs[idx];original=raw(k,ij);row=project(original,normal)
            records.append(dict(index=idx,seed=k,derivative=ij,raw=encode(original),row=encode(row)))
            for fi,c in uses:
                f=forms[fi];e=engines[f["point"]]
                axpy(f["total"],modular(row,e),c,e.p)
            if len(records)%300==0:
                w.j.check_host();print("VP05_JOINT_REPLAY",sec,len(records),len(users),flush=True)
        for f in forms:
            n,t=f["point"],f["target"];row=dict(base[n][t])
            axpy(row,f.pop("total"),-1,engines[n].p)
            require({k:v for k,v in row.items() if sector(k)==sec and k not in masters}==
                    {k:v for k,v in f["top"] if k not in masters},"Block replay")
            base[n][t]=row
            f["remainder"]=sorted(row.items())
        screens=summarize(base,keys,masters)
        summary=dict(sector=sec,rows=len(refs),support=len(users),points=state)
        w.b.r.check_pins(pins);w.j.check_host()
        result=dest/f"sector{sec}_{time.time_ns()}.json"
        w.j.cov.save_report(result,dict(status=STATUS,summary=summary,forms=forms,screens=screens,
             exact_source_records=records,substitutions=[dict(key=k,kind=t,terms=encode(v)) for k,(t,v) in sorted(used.items())],
             previous_blocks=finished,evidence=pins,code_sha256=file_hash(__file__),full_closure_proven=False,promotion_ready=False))
        finished.append(dict(summary,path=str(result),sha256=file_hash(result)))
        tmp=index.with_suffix(".tmp");tmp.write_text(json.dumps(dict(fingerprint=fp,blocks=finished),indent=2),encoding="utf-8")
        os.replace(tmp,index)
        print("VP05_JOINT_BLOCK",json.dumps(finished[-1]),flush=True)
        normal.cache_clear()
        Block.order.cache_clear()
    screens=summarize(base,keys,masters)
    both=sum(all(set(base[n][i])<=masters for n in range(2)) for i in range(20))
    w.b.r.check_pins(pins)
    w.b.r.check_pins({x["path"]:x["sha256"] for x in finished})
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,blocks=finished,screens=screens,both_candidate_only=both,initial_both_upper=initial_upper,final_both_upper=upper_overlap(base,keys,masters),evidence=pins,
        production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(both_candidate_only=both,points=[{k:v for k,v in s.items() if k!="targets"} for s in screens],
                              path=str(result))),flush=True)


if __name__=="__main__":run()
