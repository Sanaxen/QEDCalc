"""Sparse exact replay of the 13 pure-stage target relations."""
import json,time
from examples import three_loop_stage5_vp05_202203_lower_local_rank as l
j=l.j;f=l.f;sp=j.sp
ROOT=l.ROOT.parent/"vp05_stage5_202203_lower_exact_all"
PURE=ROOT.parent/"vp05_stage5_202203_lower_exact"/"report_1796938501314208200.json"
PURE_SHA="26ba3c05000c5826e7791b53729b20c3d9890666bc3da84ae0220caa2f5aeeba"
REPORTS=[(l.ROOT/"report_1796937925788482700.json","743cde4ae9c0cb0ab60eac04698ea513edd3be93167ccfb11064eebc95582e26"),(l.ROOT.parent/"vp05_stage5_202203_lower_local_rank_195201"/"report_1796938163929190700.json","26c47fa038c6a34b480cf66b143dd37d8fdc94d7e8cb6718b5566e93c5a5802b")]
def add(row,other,c,clean):
    for k,v in other.items():
        x=clean(row.get(k,0)+c*v)
        if x:row[k]=x
        else:row.pop(k,None)
def reduce_trace(row,piv,key,clean,guard):
    row=dict(row);weights={};free={}
    while row:
        guard()
        if len(row)+len(free)>4096:raise j.Cap("exact fill")
        k=max(row,key=key)
        if k not in piv:free[k]=row.pop(k);continue
        pr,w=piv[k];c=row[k]
        add(row,pr,-c,clean);add(weights,w,-c,clean)
    return free,weights
def build(rows,key,clean,inv,guard):
    piv={}
    for i,row in enumerate(rows):
        n,w=reduce_trace(row,piv,key,clean,guard)
        if not n:continue
        w[i]=clean(w.get(i,0)+1)
        k=max(n,key=key);s=inv(n[k])
        piv[k]=({h:clean(v*s) for h,v in n.items()},{h:clean(v*s) for h,v in w.items() if v})
    return piv
def enc(row):return [[list(k),v] for k,v in sorted(row.items())]
def run():
    start=time.monotonic()
    def guard():
        if time.monotonic()-start>240:raise TimeoutError("exact budget")
        j.check_host()
    def clean(x):
        guard();v=sp.cancel(x)
        if len(str(v))>16000:raise j.Cap("exact coefficient")
        return v
    pins={str(l.SOURCE):l.SHA,**{str(p):h for p,h in REPORTS}}
    j.b.r.check_pins(pins);src=j.b.v.load(l.SOURCE)
    pins.update(src["evidence"]);pins[str(l.SOURCE)]=l.SHA
    reports=[j.b.v.load(p) for p,h in REPORTS]
    j.b.v.require(reports[0]["status"]=="VP05_STAGE5_LOWER_LOCAL_RANK_NOT_RETENTION" and reports[1]["status"]=="VP05_STAGE5_LOWER_LOCAL_RANK_195201_NOT_RETENTION","Report scope")
    j.b.v.require(reports[0]["evidence"]=={**src["evidence"],str(l.SOURCE):l.SHA} and reports[1]["evidence"]=={**reports[0]["evidence"],str(REPORTS[0][0]):REPORTS[0][1]},"Evidence chain")
    j.b.r.check_pins(pins)
    boundary=j.b.v.load(j.s.lower.SOURCE);report=j.b.v.load(j.SOURCE)
    j.b.v.require(pins.get(str(j.s.lower.SOURCE))==j.s.lower.SHA and pins.get(str(j.SOURCE))==j.SHA,"Rule pins")
    masters={tuple(k) for x in boundary["obligations"] if x["seed"]=="r8s6d2" for k in x["candidate_targets"]}
    rules={tuple(k):j.s.lower.decode(v) for k,v in report["integrated_rules"]}
    j.b.v.require(len(masters)==63 and len(rules)==139 and all(set(v)<=masters for v in rules.values()),"Rules")
    kernel=j.m.old.build_kernel(j.m.old.build_family_spec("VP05_full").propagators)
    j.b.v.require(j.m.old.digest(kernel)==j.b.f.e.b.c.PIN,"Kernel")
    j.b.r.check_pins({str(PURE):PURE_SHA})
    pure=j.b.v.load(PURE)
    j.b.v.require(pure["status"]=="VP05_STAGE5_LOWER_EXACT_NOT_RETENTION" and pure["stop"]=="completed" and pure["proved"]==13 and pure["evidence"]==pins,"Pure receipt")
    pins[str(PURE)]=PURE_SHA
    audited={}
    for item in pure["results"]:
        guard();sec=item["sector"];k=tuple(item["target"])
        j.b.v.require(k not in audited and sec in (139,201) and f.sector(k)==sec and not item["rule_corrections"],"Pure audit scope")
        lane=next(x for x in src["lanes"] if x["sector"]==sec)
        allowed={(tuple(x["seed"]),tuple(x["operator"])):x for x in lane["local_ibp"]["verified"] if not x["outside_sector_terms"]}
        combined={};seen=set()
        for ref in item["source_coefficients"]:
            seed=tuple(ref["seed"]);ij=tuple(ref["operator"])
            j.b.v.require((seed,ij) in allowed and (seed,ij) not in seen,"Pure source scope")
            seen.add((seed,ij));raw=j.p.q.exact_row(seed,kernel[ij],*ij)
            j.b.v.require(j.p.encode(raw)==allowed[seed,ij]["raw"],"Pure regenerated source")
            add(combined,raw,sp.sympify(ref["coefficient"]),clean)
        normal={tuple(h):sp.sympify(v) for h,v in item["normal"]}
        expected={k:sp.S.One};add(expected,normal,-1,clean)
        j.b.v.require(combined==expected and k not in normal and bool(seen),"Independent pure certificate replay")
        previous=next(x for x in reports[0 if sec==139 else 1]["results"] if x["sector"]==sec)
        check=next(x for x in previous["stages"][0]["checks"] if tuple(x["target"])==k)
        j.b.v.require(all(enc(j.p.field_row(normal,pt))==n for pt,n in zip(j.p.old.POINTS,check["normal"])),"Pure sample replay")
        audited[k]=normal
    j.b.v.require(len(audited)==13,"Pure audit count")
    print("VP05_LOWER_EXACT_PURE_AUDIT",json.dumps({"proved":len(audited),"original_ibp_only":True}),flush=True)
    ROOT.mkdir(exist_ok=True);results=[];stop="completed";inventory=[];failed=[]
    try:
        for sec,npure,nexpected,ri in ((139,512,3,0),(195,512,8,1),(201,512,42,1)):
            lane=next(x for x in src["lanes"] if x["sector"]==sec)
            prior=next(x for x in reports[ri]["results"] if x["sector"]==sec)
            stage=prior["stages"][-1]
            targets={tuple(x["key"]) for x in lane["targets"]}
            entries=sorted(lane["local_ibp"]["verified"],key=lambda x:(x["outside_sector_terms"]!=0,x["seed"],x["operator"]))[:npure]
            refs=[(tuple(x["seed"]),tuple(x["operator"])) for x in entries]
            j.b.v.require(len(set(refs))==npure and [[list(k),list(ij)] for k,ij in refs]==prior["sources"][:npure],"Ordered sources")
            raw=[];rows=[];used_rules=set()
            for x,(k,ij) in zip(entries,refs):
                guard();r=j.p.q.exact_row(k,kernel[ij],*ij)
                j.b.v.require(j.p.encode(r)==x["raw"] and all(f.sector(h)&sec==f.sector(h) for h in r) and sum(f.sector(h)!=sec for h in r)==x["outside_sector_terms"],"Raw pure row")
                raw.append(r);out={}
                for h,v in r.items():
                    if h in rules:used_rules.add(h)
                    add(out,rules.get(h,{h:sp.S.One}),v,clean)
                rows.append(out)
            key=lambda k:l.order(k,sec,targets,masters)
            lanes=[]
            for pt in j.p.old.POINTS:
                p=pt[0];mod=lambda x:x%p
                piv=build([j.p.field_row(r,pt) for r in rows],key,mod,lambda x:pow(x,-1,p),guard)
                lanes.append(piv)
            selected=[]
            for x in stage["checks"]:
                k=tuple(x["target"])
                j.b.v.require(k in targets and k not in rules,"Target scope")
                ns=[];ws=[]
                for pt,piv in zip(j.p.old.POINTS,lanes):
                    n,w=reduce_trace({k:1},piv,key,lambda x:x%pt[0],guard)
                    ns.append(enc(n));ws.append(w)
                j.b.v.require(ns==x["normal"],"Modular replay mismatch")
                if ns[0]!=[[list(k),1]]:
                    selected.append((k,x,set(ws[0])|set(ws[1])))
            j.b.v.require(len(selected)==nexpected,"Target count")
            keys={k for k,x,ids in selected}
            old={k for k in audited if f.sector(k)==sec}
            inventory.append({"sector":sec,"all_stage":len(keys),"overlap":len(keys&old),"pure_only":[list(k) for k in sorted(old-keys)],"new_targets":len(keys-old)})
            print("VP05_LOWER_EXACT_ALL_INVENTORY",json.dumps(inventory[-1]),flush=True)
            for k,x,indices in sorted(selected,key=lambda t:(len(t[2]),t[0])):
                guard()
                # Reuse independently audited pure proof only when both sampled normals agree.
                # For all-stage certificates independently replay even overlapping keys.
                # Replay only rows participating in either modular certificate.
                ids=sorted(indices)
                sub=[rows[i] for i in ids]
                ep=build(sub,key,clean,lambda v:clean(1/v),guard)
                normal,w=reduce_trace({k:sp.S.One},ep,key,clean,guard)
                # target - normal = -sum(w_i * substituted original row_i)
                cert={ids[i]:clean(-v) for i,v in w.items() if v}
                combined={}
                for i,v in cert.items():add(combined,raw[i],v,clean)
                # Explicitly account for substitutions as identities I_h - rule(h)=0.
                corrections={}
                for h in sorted(set(combined)&used_rules):
                    v=combined[h];corrections[h]=clean(-v)
                for h,v in corrections.items():
                    identity={h:sp.S.One};add(identity,rules[h],-1,clean)
                    add(combined,identity,v,clean)
                expected={k:sp.S.One};add(expected,normal,-1,clean)
                j.b.v.require(combined==expected,"Original IBP exact replay")
                match=all(enc(j.p.field_row(normal,pt))==n for pt,n in zip(j.p.old.POINTS,x["normal"]))
                if not (match and k not in normal and all(key(h)<key(k) for h in normal)):
                    failed.append({"sector":sec,"target":list(k),"reason":"sparse_support_mismatch","source_count":len(ids)})
                    print("VP05_LOWER_EXACT_ALL_MISMATCH",json.dumps(failed[-1]),flush=True)
                    continue
                item={"sector":sec,"target":list(k),"normal":j.p.encode(normal),"source_coefficients":[{"seed":list(refs[i][0]),"operator":list(refs[i][1]),"coefficient":str(v)} for i,v in sorted(cert.items())],"rule_corrections":[[list(h),str(v)] for h,v in sorted(corrections.items())],"original_ibp_replay":True,"two_point_match":True,"proof_relative_to_pinned_rules":True}
                item["prior_pure_target"]=k in audited
                item["same_exact_pure_rule"]=k in audited and normal==audited[k]
                results.append(item)
                print("VP05_LOWER_EXACT_TARGET",json.dumps({"sector":sec,"target":list(k),"sources":len(cert),"terms":len(normal),"rules":len(corrections)}),flush=True)
    except (j.Cap,TimeoutError) as exc:stop=str(exc)
    j.b.r.check_pins(pins)
    path=ROOT/f"report_{time.time_ns()}.json"
    j.cov.save_report(path,{"status":"VP05_STAGE5_LOWER_EXACT_ALL_NOT_RETENTION","stop":stop,"results":results,"proved":len(results),"expected":53,"pure_audited":len(audited),"inventory":inventory,"failed":failed,"evidence":pins,"full_closure_proven":False,"promotion_ready":False})
    print("VP05_LOWER_EXACT_ALL_REPORT",str(path),flush=True)
    print("VP05_STAGE5_LOWER_EXACT_ALL_NOT_RETENTION",json.dumps({"proved":len(results),"stop":stop,"elapsed_s":round(time.monotonic()-start,2)}),flush=True)
def main():
    with j.b.c._controller_lock():
        j.b.c._cache_registry_once()
        j.b.v.require(set(j.b.c.execution_families())==set(j.b.c._load_deferred()["active"])=={"VP05_full"},"Registry scope")
        run()
if __name__=="__main__":main()
