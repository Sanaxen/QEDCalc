"""Full-row modular continuation of the nineteen remaining VP05 targets."""
import json
import os
import sys
import time
import subprocess
from pathlib import Path
from collections import Counter
from functools import lru_cache
from examples.three_loop_stage5_vp05_remaining_top_batch import (
    SHA as AFFINE_SHA, INTEGRATED_SHA, read_rules, POINTS, sector, geometry,
    F, decode, encode, require, digest, file_hash,
)
from examples.three_loop_stage5_vp05_remaining_joint_block import SHA as TOP_SHA,sparse,summarize
from examples.three_loop_stage5_vp05_remaining_residual_exact import SHA as JOINT_SHA
from examples.three_loop_stage5_vp05_remaining_206_exact_certificate import TARGET
from examples.three_loop_stage5_vp05_203_independent_audit import parse,mod_value
from examples.three_loop_stage5_vp05_205_top_witness import axpy
from examples.three_loop_stage5_vp05_205_lower_block import seeds

SHA="6f7af48d27d9968d9b51bcc222c92ba2535fd1df802c45dafb75835fe6509411"
STATUS="VP05_REMAINING_COUPLED_RANK_NOT_RETENTION"
MAX_SEEDS_PER_SECTOR=400


class Coupled:
    def __init__(self,point,masters,protected):
        self.point=point;self.p=point[0];self.masters=masters;self.protected=protected
        self.piv={};self.nodes={};self.ops=0;self.relations=0;self.relation_examples=[]
        self.order=lru_cache(maxsize=131072)(self._order)
    def _order(self,k):
        sec=sector(k)
        return (k in self.masters,-sec.bit_count(),sec,k in self.protected,-sum(abs(v) for v in k),k)
    def insert(self,raw,idx):
        row=dict(raw);deps=[]
        while row:
            k=min(row,key=self.order)
            if k in self.masters:
                self.relations+=1
                if len(self.relation_examples)<3:self.relation_examples.append(dict(index=idx,row=sorted(row.items()),deps=deps))
                return
            if k in self.piv:
                node,pivot=self.piv[k];c=row[k];deps.append((node,c))
                self.ops+=len(pivot);axpy(row,pivot,-c,self.p)
            else:
                inv=pow(row[k],-1,self.p)
                self.piv[k]=(idx,{j:v*inv%self.p for j,v in row.items()})
                self.nodes[idx]=(inv,deps);return
    def expand(self,weights):
        weights=dict(weights)
        for idx in reversed(self.nodes):
            c=weights.get(idx,0)
            if not c:continue
            inv,deps=self.nodes[idx];c=c*inv%self.p;weights[idx]=c
            for prev,v in deps:axpy(weights,{prev:v},-c,self.p)
        return weights
    def form(self,expression,witness=False):
        row=dict(expression);out={};weights={}
        while row:
            k=min(row,key=self.order)
            if k not in self.piv:out[k]=row.pop(k)
            else:
                node,pivot=self.piv[k];c=row[k]
                if witness:axpy(weights,{node:1},c,self.p)
                axpy(row,pivot,-c,self.p)
        if witness:weights=self.expand(weights)
        return out,weights


def valid_seed(k,sec):
    return sector(k)==sec and sum(max(x,0) for x in k)<=9 and sum(max(-x,0) for x in k)<=7


def local_plan(sec,focus,limit=MAX_SEEDS_PER_SECTOR):
    """Actual residual and symmetry partner seeds, then local neighbors."""
    focus={k for k in focus if valid_seed(k,sec)}
    require(focus,"Empty focus")
    n=sec.bit_count();seen=set();out=[]
    def add(keys):
        for k in sorted(set(keys),key=lambda k:(sum(abs(x) for x in k),k)):
            if k not in seen and valid_seed(k,sec) and len(out)<limit:
                seen.add(k);out.append(k)
    def neighbors(keys):
        result=set()
        for k in keys:
            for i in range(12):
                for delta in (-1,1):
                    j=list(k);j[i]+=delta;j=tuple(j)
                    if valid_seed(j,sec):result.add(j)
        return result
    add(focus)
    near=neighbors(focus);add(near)
    add(seeds(sec,n+1,1))
    add(neighbors(near))
    return out


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_202203_joint_replay as jr
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host();root=link.ROOT
    path=root/"vp05_stage5_remaining_206_exact_certificate"/"report_1798497390726548000.json"
    cert=link.load_pin(path,SHA)
    require(cert["status"]=="VP05_206_EXACT_CERTIFICATE_NOT_RETENTION" and cert["certificate_complete"] and
            cert["independent_exact_combination_verified"] and all(cert["samples"]) and tuple(cert["target"])==TARGET,"206 certificate scope")
    jp=root/"vp05_stage5_remaining_joint_block"/"report_1798495216241980000.json"
    tp=root/"vp05_stage5_remaining_top_batch"/"report_1798470530689013400.json"
    joint=link.load_pin(jp,JOINT_SHA);top=link.load_pin(tp,TOP_SHA)
    pins=dict(cert["evidence"])
    def pin(p,h):
        p=str(p);require(p not in pins or pins[p]==h,"Evidence conflict");pins[p]=h
    for p,h in ((path,SHA),(jp,JOINT_SHA),(tp,TOP_SHA)):pin(p,h)
    for item in joint["blocks"]+top["sectors"]:pin(item["path"],item["sha256"])
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    affine=link.load_pin(root/"vp05_stage5_local_affine_target_review"/"report_1798423665720206700.json",AFFINE_SHA)
    integrated=link.load_pin(root/"vp05_stage5_205_integrated_review"/"report_1798423038484448100.json",INTEGRATED_SHA)
    known=read_rules(link,masters,integrated,affine)
    extra={tuple(k):decode(v) for k,v in cert["verified_residual_rules"]}
    extra[TARGET]=decode(cert["exact_rule"])
    require(len(extra)==8 and all(k not in masters and set(v)<=masters for k,v in extra.items()),"New candidate rules")
    eq={tuple(k):decode(v) for k,v in cert["equivalence_rules"]}
    require(len(eq)==8 and all(k not in masters and len(v)==1 and next(iter(v.values()))==F.one and not set(v)&set(eq) for k,v in eq.items()),"Equivalence scope")
    keys=[tuple(t["target"]) for t in cert["screens"][0]["targets"] if tuple(t["target"])!=TARGET]
    base=[]
    for n,s in enumerate(cert["screens"]):
        require(tuple(s["point"])==POINTS[n] and [tuple(t["target"]) for t in s["targets"] if tuple(t["target"])!=TARGET]==keys,"Target inventory")
        base.append([sparse(t["remainder"],POINTS[n][0]) for t in s["targets"] if tuple(t["target"])!=TARGET])
    residuals={k for rows in base for row in rows for k in row if k not in masters}
    require(len(keys)==len(set(keys))==19 and len(masters)==63 and len(residuals)==13,"Residual scope")
    focus=set(residuals)
    # Use verified unit identities to seed representative and partner sectors.
    for k,row in eq.items():
        if set(row)&residuals:focus.add(k)
    groups={s:{k for k in focus if sector(k)==s} for s in sorted(map(sector,focus))}
    order=sorted(groups,key=lambda s:(s.bit_count(),s))
    plan={s:local_plan(s,groups[s]) for s in order}
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props);require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    dynamic=geometry(props,jr)
    engines=[Coupled(pt,masters,set(keys)|residuals) for pt in POINTS]
    dest=root/"vp05_stage5_remaining_coupled_rank";dest.mkdir(exist_ok=True)
    fp=digest(dict(report=SHA,code=file_hash(__file__),plan=plan))
    index=dest/f"completed_{fp}.json";completed=[]
    if index.exists():
        state=json.loads(index.read_text(encoding="utf-8"))
        require(state["fingerprint"]==fp,"Checkpoint fingerprint")
        completed=state["stages"]
        require([x["sector"] for x in completed]==order[:len(completed)],"Checkpoint order")
        w.b.r.check_pins({x["path"]:x["sha256"] for x in completed})
    coefficient=lru_cache(maxsize=32768)(parse)
    @lru_cache(maxsize=65536)
    def ev(n,c):return mod_value(c,POINTS[n])
    @lru_cache(maxsize=32768)
    def substitute(k,mode):
        if k in extra:return extra[k]
        if k in eq:return eq[k]
        if mode=="saved":return {k:F.one}
        if k in known:return known[k]
        tag,row=dynamic(k)
        return {k:F.one} if row is None else row
    def modular(items,n,mode):
        out={};p=POINTS[n][0]
        for j,c in items:
            k=tuple(j);v=ev(n,coefficient(c))
            if v:axpy(out,{h:ev(n,a) for h,a in substitute(k,mode).items()},v,p)
        return out
    # Source reference and modular inventory are retained for direct replay.
    refs=[];modrows=[[],[]];seen=set();singular=[[],[]]
    def add(rec,item,mode):
        k,ij=tuple(rec["seed"]),tuple(rec["derivative"])
        ref=(k,ij)
        if ref in seen:return
        seen.add(ref)
        idx=len(refs)
        refs.append(dict(index=idx,seed=k,derivative=ij,source_path=item["path"],source_sha256=item["sha256"],source_index=rec["index"],projection=mode))
        items=rec["row"] if mode=="saved" else rec["raw"]
        for n,e in enumerate(engines):
            try:row=modular(items,n,mode)
            except (RuntimeError,ValueError) as exc:
                if not (str(exc)=="Singular source denominator at rank point" or isinstance(exc,ValueError) and "not invertible" in str(exc)):raise
                singular[n].append(idx);row={}
            modrows[n].append(row);e.insert(row,idx)
    def state(label):
        result=[]
        for n,e in enumerate(engines):
            out=[e.form({k:1})[0] for k in keys]
            rem={k for row in out for k in row if k not in masters}
            direct=sum(set(e.form({k:1})[0])<=masters for k in residuals)
            result.append(dict(point=e.point,rank=len(e.piv),ops=e.ops,relations=e.relations,
                               candidate_only=sum(set(row)<=masters for row in out),
                               original_residuals_reduced=direct,nonmaster_columns=len(rem)))
        print(label,json.dumps(dict(rows=len(refs),points=result)),flush=True)
        return all(x["candidate_only"]==len(keys) for x in result)
    # Use all retained source witnesses including the rows previously projected
    # to separate upper blocks. Full rows now participate, not only top terms.
    items=sorted(top["sectors"]+joint["blocks"],key=lambda x:(x["sector"].bit_count(),x["sector"]))
    for item in items:
        data=link.load_pin(Path(item["path"]),item["sha256"])
        for rec in data["exact_source_records"]:add(rec,item,"saved")
        print("VP05_COUPLED_REUSE",item["sector"],len(refs),flush=True);w.j.check_host()
    done=state("VP05_COUPLED_REUSED_STATE")
    for item in completed:
        data=link.load_pin(Path(item["path"]),item["sha256"])
        require(data["fingerprint"]==fp and data["sector"]==item["sector"],"Checkpoint source scope")
        for rec in data["records"]:add(rec,item,"new")
        done=state("VP05_COUPLED_RESUME_STATE")
    for sec in order[len(completed):]:
        if done:break
        fresh=[];seq=plan[sec]
        for i,k in enumerate(seq,1):
            for ij in sorted(kernel):
                if (k,ij) in seen:continue
                eqrow=w.f.p.q.exact_row(k,kernel[ij],*ij)
                raw={j:F.from_sympy(w.sp.sympify(v)) for j,v in eqrow.items() if v!=0}
                require(all(sector(j)&sec==sector(j) for j in raw),"IBP sector scope")
                fresh.append(dict(index=len(fresh),seed=k,derivative=ij,raw=encode(raw)))
            if i%30==0:
                w.j.check_host();print("VP05_COUPLED_GENERATE",sec,i,len(seq),len(fresh),flush=True)
        result=dest/f"sector{sec}_sources_{time.time_ns()}.json"
        w.j.cov.save_report(result,dict(fingerprint=fp,sector=sec,records=fresh))
        item=dict(sector=sec,path=str(result),sha256=file_hash(result),rows=len(fresh))
        completed.append(item)
        tmp=index.with_suffix(".tmp");tmp.write_text(json.dumps(dict(fingerprint=fp,stages=completed),indent=2),encoding="utf-8")
        os.replace(tmp,index)
        for i,rec in enumerate(fresh,1):
            add(rec,item,"new")
            if i%300==0:
                w.j.check_host();print("VP05_COUPLED_INSERT",sec,i,len(fresh),flush=True)
        done=state("VP05_COUPLED_STAGE")
        w.j.check_host()
    # Explicit finite-field source-combination replay for each target.
    final=[[],[]];witnesses=[];used=set()
    for n,e in enumerate(engines):
        for k in keys:
            row,weights=e.form({k:1},True);check={k:1}
            for i,c in weights.items():axpy(check,modrows[n][i],-c,e.p)
            require(check==row,"Full source witness replay")
            final[n].append(row);used.update(weights)
            witnesses.append(dict(point=n,target=k,weights=sorted(weights.items()),remainder=sorted(row.items()),candidate_only=set(row)<=masters))
        w.j.check_host()
    relation_witnesses=[]
    for n,e in enumerate(engines):
        for rec in e.relation_examples:
            weights=e.expand({i:(-c)%e.p for i,c in rec["deps"]})
            weights[rec["index"]]=1
            replay={}
            for i,c in weights.items():axpy(replay,modrows[n][i],c,e.p)
            require(replay==dict(rec["row"]),"Candidate relation witness")
            used.update(weights);relation_witnesses.append(dict(point=n,row=rec["row"],weights=sorted(weights.items())))
    screens=summarize(final,keys,masters)
    both=sum(all(set(final[n][i])<=masters for n in range(2)) for i in range(len(keys)))
    w.b.r.check_pins(pins);w.b.r.check_pins({x["path"]:x["sha256"] for x in completed})
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,source_count=len(refs),support=len(used),sources=[refs[i] for i in sorted(used)],
        witnesses=witnesses,generated_stages=completed,screens=screens,both_candidate_only=both,
        candidate_relation_examples=relation_witnesses,candidate_relations=[e.relations for e in engines],singular_source_indices=singular,
        evidence=pins,code_sha256=file_hash(__file__),production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(both_candidate_only=both,rows=len(refs),support=len(used),
        points=[{k:v for k,v in s.items() if k!="targets"} for s in screens],path=str(result))),flush=True)


if __name__=="__main__":run()
