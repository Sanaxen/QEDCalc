"""Reduce the eight VP05 sector205 modular residual expressions by lower blocks."""
import argparse
import json
import subprocess
import sys
import time
from collections import Counter
from functools import lru_cache
from itertools import combinations_with_replacement
from examples.three_loop_stage5_vp05_205_top_witness import Top, axpy
from examples.three_loop_stage5_vp05_205_expansion import (
    POINTS, sector, F, mod_value, require, file_hash, project, lower_map, geometry, decode, CANDIDATE,
)

SHA="dfcebfe68f331c9b90ebc1c7b394825357a9d02926072d1d32efb7c7ea64e836"
STATUS="VP05_205_LOWER_BLOCK_NOT_RETENTION"
SECTORS=(77,141,197,201,204)


def seeds(sec,r,s):
    active=[i for i in range(12) if sec&(1<<i)]
    inactive=[i for i in range(12) if i not in active]
    for degree in range(s+1):
        for dots in range(r-len(active)+1):
            for plus in combinations_with_replacement(active,dots):
                for minus in combinations_with_replacement(inactive,degree):
                    k=[int(i in active) for i in range(12)]
                    for i in plus:k[i]+=1
                    for i in minus:k[i]-=1
                    yield tuple(k)


class Block(Top):
    def __init__(self,point,sec,targets,masters):
        super().__init__(point,targets,None)
        self.sec=sec
        self.masters=masters

    @lru_cache(maxsize=65536)
    def order(self,k):
        return (2 if k in self.masters else 1 if k in self.targets else 0,
                -sum(abs(v) for v in k),k)

    def insert(self,raw,idx):
        row={k:q for k,v in raw.items() if sector(k)==self.sec and (q:=self.value(v))}
        deps=[]
        while row:
            k=min(row,key=self.order)
            if k in self.masters:
                self.relations+=1
                return
            if k in self.piv:
                node,pivot=self.piv[k]
                c=row[k];deps.append((node,c))
                self.ops+=len(pivot)
                axpy(row,pivot,-c,self.p)
            else:
                inv=pow(row[k],-1,self.p)
                self.piv[k]=(idx,{j:v*inv%self.p for j,v in row.items()})
                self.nodes[idx]=(inv,deps)
                return

    def form(self,expression,witness=False):
        row={k:v for k,v in expression.items() if sector(k)==self.sec}
        out={};weights={}
        while row:
            k=min(row,key=self.order)
            if k not in self.piv:
                out[k]=row.pop(k)
            else:
                node,pivot=self.piv[k];c=row[k]
                if witness:axpy(weights,{node:1},c,self.p)
                axpy(row,pivot,-c,self.p)
        if witness:
            for idx in reversed(self.nodes):
                c=weights.get(idx,0)
                if not c:continue
                inv,deps=self.nodes[idx]
                c=c*inv%self.p;weights[idx]=c
                for prev,v in deps:axpy(weights,{prev:v},-c,self.p)
        return out,weights


def run():
    parser=argparse.ArgumentParser()
    parser.add_argument("--resume")
    args=parser.parse_args()
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    path=link.ROOT/"vp05_stage5_205_top_witness"/"report_1798410000335972000.json"
    old=link.load_pin(path,SHA)
    pins=dict(old["evidence"]);pins[str(path)]=SHA;w.b.r.check_pins(pins)
    manifest=link.load_pin(link.MANIFEST,link.MANIFEST_SHA)
    masters=link.keys(manifest["candidate_masters"])
    require(len(masters)==63 and CANDIDATE in masters,"Candidate scope")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    parent=link.load_pin(link.PARENT,link.PARENT_SHA)
    rules={link.key(k):decode(v) for k,v in parent["integrated_rules"]}
    require(all(set(v)<=masters for v in rules.values()),"Parent rules")
    normal=lower_map(masters,rules,geometry(props,jr),{})
    base=[];keys=[]
    for n,screen in enumerate(old["screens"]):
        require(tuple(screen["point"])==POINTS[n] and screen["top_resolved"]==8,"Point scope")
        keys.append([tuple(f["target"]) for f in screen["targets"]])
        base.append([{tuple(k):v for k,v in f["remainder"]} for f in screen["targets"]])
    require(len(base)==2 and keys[0]==keys[1] and len(keys[0])==8,"Target scope")
    dest=link.ROOT/"vp05_stage5_205_lower_block";dest.mkdir(exist_ok=True)
    def raw(k,ij):
        row=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in row.items() if v!=0}
    def dump(name,payload):
        result=dest/f"{name}_{time.time_ns()}.json"
        w.j.cov.save_report(result,payload)
        print("VP05_205_LOWER_REPORT",str(result),flush=True)
        return result
    summaries=[]
    if args.resume:
        from pathlib import Path
        checkpoint=Path(args.resume)
        with checkpoint.open(encoding="utf-8") as inp:
            saved=json.load(inp)
        require(saved["status"]==STATUS and saved["code_sha256"]==file_hash(__file__)
                and saved["evidence"]==pins,"Checkpoint identity")
        summaries=list(saved["previous_blocks"])
        summaries.append(dict(saved["summary"],path=str(checkpoint),sha256=file_hash(checkpoint)))
        require([x["sector"] for x in summaries]==list(SECTORS[:len(summaries)]),"Checkpoint order")
        w.b.r.check_pins({x["path"]:x["sha256"] for x in summaries})
        require({(f["point"],f["target"]) for f in saved["forms"]}=={(n,t) for n in range(2) for t in range(8)}
                and len(saved["forms"])==16,"Checkpoint forms")
        for f in saved["forms"]:
            n,t=f["point"],f["target"]
            row={tuple(k):v for k,v in f["remainder"]}
            require(len(row)==len(f["remainder"]) and all(0<v<POINTS[n][0] for v in row.values()),"Checkpoint row")
            base[n][t]=row
        print("VP05_205_LOWER_RESUMED",len(summaries),flush=True)
    for sec in SECTORS[len(summaries):]:
        targets={k for forms in base for row in forms for k in row if sector(k)==sec and k not in masters}
        engines=[Block(pt,sec,targets,masters) for pt in POINTS]
        refs=[];seen=set()
        def stats():
            return [dict(rank=len(e.piv),ops=e.ops,relations=e.relations,
                         resolved=sum(set(e.form(row)[0])<=masters for row in base[n]),
                         residual=len({k for row in base[n] for k in e.form(row)[0] if k not in masters}))
                    for n,e in enumerate(engines)]
        for r,s in ((5,2),(5,3),(6,3)):
            for i,k in enumerate(seeds(sec,r,s),1):
                if k in seen:continue
                seen.add(k)
                for ij in sorted(kernel):
                    eq=raw(k,ij)
                    # Same-sector projection is sufficient for the search; all lower terms
                    # are restored in the source replay below.
                    eq=project({j:v for j,v in eq.items() if sector(j)==sec},
                               lambda j:rules.get(j,{j:F.one}) if j not in masters else {j:F.one})
                    for e in engines:e.insert(eq,len(refs))
                    refs.append((k,ij))
                if i%60==0:
                    w.j.check_host()
                    print("VP05_205_LOWER_PROGRESS",sec,r,s,len(refs),json.dumps(stats()),flush=True)
            state=stats()
            print("VP05_205_LOWER_SHELL",sec,r,s,len(refs),json.dumps(state),flush=True)
            if all(x["resolved"]==8 for x in state):break
        forms=[];users={}
        for n,e in enumerate(engines):
            for t,row in enumerate(base[n]):
                top,weights=e.form(row,True)
                forms.append(dict(point=n,target=t,top=sorted(top.items()),weights=sorted(weights.items()),total={}))
                for idx,c in weights.items():users.setdefault(idx,[]).append((len(forms)-1,c))
        for i,(idx,uses) in enumerate(sorted(users.items()),1):
            row=project(raw(*refs[idx]),normal)
            for fi,c in uses:
                f=forms[fi];e=engines[f["point"]]
                q={k:v for k,a in row.items() if (v:=e.value(a))}
                axpy(f["total"],q,c,e.p)
            if i%300==0:print("VP05_205_LOWER_REPLAY",sec,i,len(users),flush=True)
        for f in forms:
            n,t=f["point"],f["target"];e=engines[n]
            residual=dict(base[n][t])
            axpy(residual,f.pop("total"),-1,e.p)
            require({k:v for k,v in residual.items() if sector(k)==sec}==dict(f["top"]),"Block witness replay")
            base[n][t]=residual
            f["remainder"]=sorted(residual.items())
        w.b.r.check_pins(pins);w.j.check_host()
        summary=dict(sector=sec,rows=len(refs),support=len(users),points=state)
        report=dump(f"sector{sec}",dict(status=STATUS,summary=summary,sources=refs,forms=forms,evidence=pins,
             previous_blocks=summaries,code_sha256=file_hash(__file__),full_closure_proven=False,promotion_ready=False))
        summaries.append(dict(summary,path=str(report),sha256=file_hash(report)))
        print("VP05_205_LOWER_BLOCK",json.dumps(summary),flush=True)
    results=[]
    for n,pt in enumerate(POINTS):
        rows=[];free=set()
        for k,row in zip(keys[n],base[n]):
            rest=set(row)-masters;free.update(rest)
            rows.append(dict(target=k,remainder=sorted(row.items()),candidate_only=not rest))
        results.append(dict(point=pt,candidate_only=sum(t["candidate_only"] for t in rows),
            residual_by_sector=Counter(map(sector,free)),targets=rows))
    dump("report",dict(status=STATUS,blocks=summaries,screens=results,evidence=pins,
         code_sha256=file_hash(__file__),production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps([{k:v for k,v in x.items() if k!="targets"} for x in results]),flush=True)


if __name__=="__main__":
    run()
