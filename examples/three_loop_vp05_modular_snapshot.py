"""Deterministic bounded modular cache; never an exact proof."""
import hashlib,json,os,time
from pathlib import Path
from examples import three_loop_stage5_vp05_202203_dot_focus as f
MAX_BYTES=128*1024**2
def require(ok,msg):
    if not ok:raise ValueError(msg)
def encode(piv):
    return [[list(k),[[list(j),v] for j,v in sorted(row.items())]] for k,row in sorted(piv.items())]
def decode(data,prime,order,allowed,rank,terms,guard):
    require(len(data)==rank,"rank")
    piv={};total=0
    for i,(key,items) in enumerate(data):
        if i%128==0:guard()
        k=tuple(key)
        require(len(k)==12 and all(type(x) is int for x in k) and k not in piv and allowed(k),"pivot key")
        row={}
        for j,v in items:
            j=tuple(j)
            require(len(j)==12 and all(type(x) is int for x in j) and j not in row and type(v) is int and 0<v<prime,"coefficient")
            row[j]=v
        require(row.get(k)==1 and len(row)<=f.p.MAX_FILL and max(row,key=order)==k,"triangular pivot")
        total+=len(row);require(total<=terms,"term cap")
        piv[k]=row
    require(total==terms,"term count")
    return piv
def main_order(k,candidates):
    return (k not in candidates,f.p.f.e.b.c.key(k))
def aux_order(k,residuals,candidates,upper):
    return (3 if k not in residuals and k not in candidates else 2 if k in upper else 1 if k in residuals else 0,k)
def dump(path,payload):
    path=Path(path);tmp=path.with_suffix(".tmp")
    require(not path.exists() and not tmp.exists(),"cache destination exists")
    try:
        with tmp.open("x",encoding="utf-8",newline="\n") as out:
            json.dump(payload,out,separators=(",",":"),sort_keys=True,allow_nan=False)
            out.flush();os.fsync(out.fileno())
        require(tmp.stat().st_size<=MAX_BYTES,"cache file cap")
        os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()
    return f.b.v.digest(path)
def load(path,sha):
    path=Path(path)
    require(path.stat().st_size<=MAX_BYTES and f.b.v.digest(path)==sha,"cache hash/size")
    with path.open(encoding="utf-8") as src:return json.load(src)
def pack(engines,aux,pool,candidates,count,focus,pins,checks):
    return {"schema":"vp05_modular_snapshot_v1","proof":False,"evidence":pins,"points":[list(pt) for pt in f.p.old.POINTS],"pool":[[list(k),list(ij)] for k,ij in pool],"candidates":[list(k) for k in sorted(candidates)],"residuals":[[list(k),v] for k,v in sorted(count.items())],"upper":[list(k) for k in sorted(focus)],"checks":checks,"lanes":[{"main":encode(e.piv),"aux":encode(a.piv),"main_stats":e.telemetry(),"aux_stats":a.stats()} for e,a in zip(engines,aux)]}
def restore(data,expected,pins,deadline,guard):
    require(data["schema"]=="vp05_modular_snapshot_v1" and data["proof"] is False and data["evidence"]==pins,"cache scope")
    require(data["points"]==[list(pt) for pt in f.p.old.POINTS] and len(data["lanes"])==2,"points")
    for key in ("pool","candidates","residuals","upper","checks"):
        require(data[key]==expected[key],"cache "+key)
    candidates={tuple(k) for k in data["candidates"]};count={tuple(k):v for k,v in data["residuals"]};upper={tuple(k) for k in data["upper"]}
    engines=[];aux=[]
    for pt,lane,ref in zip(f.p.old.POINTS,data["lanes"],expected["lanes"]):
        guard()
        st=lane["main_stats"];at=lane["aux_stats"]
        require(st==ref["main_stats"] and at==ref["aux_stats"] and st["candidate_relations"]==0 and not any(at[k] for k in ("upper_rank","lower_rank","candidate_relations")),"stats")
        require(st["terms"]+at["terms"]<=f.AUX_TOTAL_CAP,"combined term cap")
        e=f.Engine(pt[0],candidates,deadline);a=f.Auxiliary(e,count,candidates,upper)
        e.piv=decode(lane["main"],pt[0],lambda k:main_order(k,candidates),lambda k:k not in candidates,st["rank"],st["terms"],guard)
        a.piv=decode(lane["aux"],pt[0],lambda k:aux_order(k,set(count),candidates,upper),lambda k:k not in candidates,at["rank"],at["terms"],guard)
        e.terms=st["terms"];e.ops=st["ops"];e.probe_ops=st["probe_ops"];e.max_fill=st["max_fill"];e.expanded_guard=True
        a.terms=at["terms"]
        require(e.telemetry()==st and a.stats()==at,"restored stats")
        engines.append(e);aux.append(a)
    return engines,aux
