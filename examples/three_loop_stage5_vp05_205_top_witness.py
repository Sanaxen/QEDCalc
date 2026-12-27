"""Sector 205 top-only modular elimination, with source witness and lower replay."""
import json
import sys
import subprocess
import time
from collections import Counter
from functools import lru_cache
from examples.three_loop_stage5_vp05_205_expansion import (
    POINTS, seeds, sector, F, mod_value, require, file_hash, project, lower_map, geometry, decode, CANDIDATE,
)

SHA="bc356ea75b5a3906c918e315d483aca7a368b27365ff3b662574b17485666c31"
STATUS="VP05_205_TOP_WITNESS_NOT_RETENTION"


def axpy(out,row,c,p):
    for k,v in row.items():
        q=(out.get(k,0)+c*v)%p
        if q:
            out[k]=q
        else:
            out.pop(k,None)


class Top:
    def __init__(self,point,targets,master):
        self.point=point
        self.p=point[0]
        self.targets=targets
        self.master=master
        self.piv={}
        self.nodes={}
        self.relations=0
        self.ops=0
        self.value=lru_cache(maxsize=16384)(lambda v:mod_value(v,point))

    @lru_cache(maxsize=65536)
    def order(self,k):
        return (2 if k==self.master else 1 if k in self.targets else 0,
                -sum(abs(v) for v in k),k)

    def insert(self,raw,idx):
        row={k:q for k,v in raw.items() if sector(k)==205 and (q:=self.value(v))}
        deps=[]
        while row:
            k=min(row,key=self.order)
            if k==self.master:
                self.relations+=1
                return
            if k in self.piv:
                node,pivot=self.piv[k]
                c=row[k]
                deps.append((node,c))
                self.ops+=len(pivot)
                axpy(row,pivot,-c,self.p)
            else:
                inv=pow(row[k],-1,self.p)
                self.piv[k]=(idx,{j:v*inv%self.p for j,v in row.items()})
                self.nodes[idx]=(inv,deps)
                return

    def normal(self,k,witness=False):
        row={k:1};out={};weights={}
        while row:
            j=min(row,key=self.order)
            if j not in self.piv:
                out[j]=row.pop(j)
            else:
                node,pivot=self.piv[j]
                c=row[j]
                if witness:
                    axpy(weights,{node:1},c,self.p)
                axpy(row,pivot,-c,self.p)
        if witness:
            # Each node refers only to earlier inserted source indices.
            for idx in reversed(self.nodes):
                c=weights.get(idx,0)
                if not c:
                    continue
                inv,deps=self.nodes[idx]
                c=c*inv%self.p
                weights[idx]=c
                for prev,v in deps:
                    axpy(weights,{prev:v},-c,self.p)
        return out,weights

    def solved(self):
        return sum(set(self.normal(k)[0])<={self.master} for k in self.targets-{self.master})


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    path=link.ROOT/"vp05_stage5_205_expansion"/"report_1798409667577430400.json"
    old=link.load_pin(path,SHA)
    pins=dict(old["evidence"]);pins[str(path)]=SHA
    w.b.r.check_pins(pins)
    manifest=link.load_pin(link.MANIFEST,link.MANIFEST_SHA)
    masters=link.keys(manifest["candidate_masters"])
    targets={tuple(t["target"]) for t in old["screens"][0]["targets"]}|{CANDIDATE}
    require(len(masters)==63 and len(targets)==9 and targets&masters=={CANDIDATE}
            and {k for k in masters if sector(k)==205}=={CANDIDATE},"Scope")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    parent=link.load_pin(link.PARENT,link.PARENT_SHA)
    normal=lower_map(masters,{link.key(k):decode(v) for k,v in parent["integrated_rules"]},geometry(props,jr),{})
    engines=[Top(pt,targets,CANDIDATE) for pt in POINTS]
    refs=[];seen=set()
    def raw(k,ij):
        row=w.f.p.q.exact_row(k,kernel[ij],*ij)
        return {j:F.from_sympy(w.sp.sympify(v)) for j,v in row.items() if v!=0}
    def add(k,ij):
        require(sector(k)==205 and ij in kernel and (k,ij) not in seen,"Source scope")
        row=raw(k,ij)
        for e in engines:
            e.insert(row,len(refs))
        refs.append((k,ij));seen.add((k,ij))
    def progress(stage):
        state=[dict(top=e.solved(),rank=len(e.piv),ops=e.ops,relations=e.relations) for e in engines]
        print("VP05_205_TOP_PROGRESS",json.dumps(dict(stage=stage,rows=len(refs),points=state)),flush=True)
        return all(x["top"]==8 for x in state)
    require(len(old["sources"])==4365,"Replay scope")
    for i,(k,ij) in enumerate(old["sources"],1):
        add(tuple(k),tuple(ij))
        if i%900==0:
            progress("replay")
    done=progress("replayed")
    for r in (6,7):
        if done:
            break
        candidates=sorted(seeds(r,3),key=lambda k:(k[5]!=-3,k[5]>=0,-max(-k[5],0),sum(abs(v) for v in k),k))
        for i,k in enumerate(candidates,1):
            fresh=[ij for ij in sorted(kernel) if (k,ij) not in seen]
            for ij in fresh:
                add(k,ij)
            if fresh and (k[5]==-3 or i%30==0):
                if progress(f"r{r}s3"):
                    done=True
                    break
            if i%60==0:
                w.j.check_host()
        if not done:
            done=progress(f"r{r}s3_end")
    # Build witnesses over the original source rows, then replay only their support.
    forms=[];users={}
    for n,e in enumerate(engines):
        for k in sorted(targets-{CANDIDATE}):
            top,weights=e.normal(k,True)
            f=dict(point_index=n,target=k,top=sorted(top.items()),weights=sorted(weights.items()),sum={})
            forms.append(f)
            for idx,c in weights.items():
                users.setdefault(idx,[]).append((len(forms)-1,c))
    for i,(idx,uses) in enumerate(sorted(users.items()),1):
        row=project(raw(*refs[idx]),normal)
        for fi,c in uses:
            f=forms[fi];e=engines[f["point_index"]]
            q={k:v for k,a in row.items() if (v:=e.value(a))}
            axpy(f["sum"],q,c,e.p)
        if i%300==0:
            print("VP05_205_TOP_WITNESS_REPLAY",i,len(users),flush=True)
    results=[]
    for f in forms:
        e=engines[f["point_index"]];top=dict(f["top"]);weighted=f.pop("sum")
        residual={f["target"]:1}
        axpy(residual,weighted,-1,e.p)
        require({k:v for k,v in residual.items() if sector(k)==205}==top,"Witness replay mismatch")
        f["remainder"]=sorted(residual.items())
        f["top_resolved"]=set(top)<={CANDIDATE}
        f["candidate_only"]=set(residual)<=masters
    for n,e in enumerate(engines):
        fs=[f for f in forms if f["point_index"]==n]
        lower={k for f in fs if f["top_resolved"] for k,v in f["remainder"] if k not in masters}
        results.append(dict(point=e.point,rank=len(e.piv),relations=e.relations,
            top_resolved=sum(f["top_resolved"] for f in fs),candidate_only=sum(f["candidate_only"] for f in fs),
            lower_residuals_by_sector=Counter(map(sector,lower)),targets=fs))
    w.b.r.check_pins(pins);w.j.check_host()
    dest=link.ROOT/"vp05_stage5_205_top_witness";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,sources=refs,screens=results,evidence=pins,
        code_sha256=file_hash(__file__),production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(rows=len(refs),support=len(users),
        points=[{k:v for k,v in x.items() if k!="targets"} for x in results],path=str(result))),flush=True)


if __name__=="__main__":
    run()
