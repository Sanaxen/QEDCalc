"""Sector 205 staged finite-field rank search, preserving lower residuals."""
from collections import Counter
from functools import lru_cache
from itertools import combinations_with_replacement
import json
import sys
import subprocess
import time

from examples.three_loop_stage5_vp05_205_probe import (
    CANDIDATE, F, decode, encode, project, mod_value, require, file_hash,
    lower_map, geometry, sector,
)

SHA = "51b94a412f88e4ac528132e9d9e68c687ee46070d2b844fed8020810e2b7fe21"
STATUS = "VP05_205_EXPANSION_DIAGNOSTIC_NOT_RETENTION"
POINTS = ((1000003,7,17),(1000033,11,19))
MAX_TERMS = 1000000
MAX_OPS = 40000000


def seeds(r, s):
    active = [i for i in range(12) if 205 & (1<<i)]
    inactive = [i for i in range(12) if i not in active]
    for degree in range(s+1):
        for dots in range(r-len(active)+1):
            for plus in combinations_with_replacement(active,dots):
                for minus in combinations_with_replacement(inactive,degree):
                    k = [int(i in active) for i in range(12)]
                    for i in plus:
                        k[i] += 1
                    for i in minus:
                        k[i] -= 1
                    yield tuple(k)


class Screen:
    def __init__(self, point, targets, masters):
        self.point = point
        self.p = point[0]
        self.targets = targets
        self.masters = masters
        self.piv = {}
        self.terms = self.ops = self.relations = 0
        self.value = lru_cache(maxsize=16384)(lambda v: mod_value(v,point))

    @lru_cache(maxsize=65536)
    def order(self,k):
        group = 3 if k in self.masters else (
            1 if k in self.targets else 0 if sector(k)==205 else 2)
        return group,-sum(abs(v) for v in k),k

    def subtract(self,row,k):
        pivot = self.piv[k]
        c = row[k]
        self.ops += len(pivot)
        for j,v in pivot.items():
            q = (row.get(j,0)-c*v)%self.p
            if q:
                row[j]=q
            else:
                row.pop(j,None)

    def insert(self,raw):
        row={k:q for k,v in raw.items() if (q:=self.value(v))}
        while row:
            k=min(row,key=self.order)
            if k in self.masters:
                self.relations += 1
                return False
            if k in self.piv:
                self.subtract(row,k)
            else:
                inv=pow(row[k],-1,self.p)
                self.piv[k]={j:v*inv%self.p for j,v in row.items()}
                self.terms+=len(row)
                return True
        return False

    def normal(self,k):
        row={k:1}
        out={}
        while row:
            j=min(row,key=self.order)
            if j in self.piv:
                self.subtract(row,j)
            else:
                out[j]=row.pop(j)
        return out

    def report(self):
        forms=[]
        for k in sorted(self.targets-self.masters):
            row=self.normal(k)
            free=set(row)-self.masters
            forms.append(dict(target=k,remainder=sorted(row.items()),
                top_resolved=not any(sector(j)==205 for j in free),
                candidate_only=not free))
        deps={tuple(j) for f in forms for j,c in f["remainder"]
              if tuple(j) not in self.masters and sector(j)!=205}
        return dict(point=self.point,pivots=len(self.piv),terms=self.terms,operations=self.ops,
            candidate_relations=self.relations,targets=forms,
            top_resolved=sum(f["top_resolved"] for f in forms),
            candidate_only=sum(f["candidate_only"] for f in forms),
            lower_residuals_by_sector=Counter(map(sector,deps)))


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    path=link.ROOT/"vp05_stage5_205_probe"/"report_1798409010592808500.json"
    old=link.load_pin(path,SHA)
    pins=dict(old["evidence"]);pins[str(path)]=SHA
    w.b.r.check_pins(pins)
    manifest=link.load_pin(link.MANIFEST,link.MANIFEST_SHA)
    masters=link.keys(manifest["candidate_masters"])
    targets={tuple(x["seed"]) for x in old["sources"]}
    require(len(targets)==9 and len(masters)==63 and targets&masters=={CANDIDATE}
            and all(sector(k)==205 for k in targets),"Target scope")
    parent=link.load_pin(link.PARENT,link.PARENT_SHA)
    rules={link.key(k):decode(v) for k,v in parent["integrated_rules"]}
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    normal=lower_map(masters,rules,geometry(props,jr),{})
    screens=[Screen(pt,targets,masters) for pt in POINTS]
    seen=set();refs=[];accepted=[[],[]]
    dest=link.ROOT/"vp05_stage5_205_expansion";dest.mkdir(exist_ok=True)
    def add(seed,ij,expected=None):
        raw=w.f.p.q.exact_row(seed,kernel[ij],*ij)
        raw={j:F.from_sympy(w.sp.sympify(v)) for j,v in raw.items() if v!=0}
        row=project(raw,normal)
        if expected is not None:
            require(raw==decode(expected["raw"]) and row==decode(expected["reduced"]),
                    "Saved exact source replay mismatch")
        ref=(seed,ij)
        require(ref not in seen,"Duplicate source")
        for n,e in enumerate(screens):
            if e.insert(row):
                accepted[n].append(len(refs))
        seen.add(ref);refs.append(ref)

    def save(stage,complete):
        results=[e.report() for e in screens]
        w.b.r.check_pins(pins);w.j.check_host()
        result=dest/f"report_{time.time_ns()}.json"
        w.j.cov.save_report(result,dict(status=STATUS,stage=stage,complete=complete,
            sources=refs,independent_source_indices=accepted,screens=results,evidence=pins,
            code_sha256=file_hash(__file__),production_inserted=False,
            full_closure_proven=False,promotion_ready=False))
        counts=[dict(top=x["top_resolved"],full=x["candidate_only"],rank=x["pivots"],
                     lower=x["lower_residuals_by_sector"],relations=x["candidate_relations"]) for x in results]
        print(STATUS,json.dumps(dict(stage=stage,rows=len(refs),points=counts,path=str(result))),flush=True)
        return all(x["top_resolved"]==8 for x in results)

    for item in old["sources"]:
        add(tuple(item["seed"]),tuple(item["derivative"]),item)
    require(len(refs)==135,"Initial inventory")
    save("initial_replay",True)
    for r,s in ((6,1),(6,2),(6,3),(7,3)):
        stage=f"r{r}s{s}"
        for i,seed in enumerate(seeds(r,s),1):
            for ij in sorted(kernel):
                if (seed,ij) not in seen:
                    add(seed,ij)
            if any(e.terms>=MAX_TERMS or e.ops>=MAX_OPS for e in screens):
                save(stage+"_resource_bound",False)
                return
            if i%60==0:
                w.j.check_host()
                print("VP05_205_EXPANSION_PROGRESS",stage,i,len(refs),flush=True)
        if save(stage,True):
            break


if __name__=="__main__":
    run()
