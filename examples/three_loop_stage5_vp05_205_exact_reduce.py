"""Exact sector205 sparse reduction with a transaction per source row.

All stored pivots are consequences of pinned exact source rows. Generic
QQ(d,z) elimination, not finite-field pivot assumptions. Separate audit pending.
"""
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from functools import lru_cache
from contextlib import closing
from examples.three_loop_stage5_vp05_203_independent_audit import (
    F, parse, require, file_hash, digest,
)

SHA="3d24b88175f0821a64b3721382f0d89b44384c0bc03165c7ccd83da1a5beee49"
STATUS="VP05_205_EXACT_REDUCTION_PENDING_INDEPENDENT_AUDIT"
POINTS=((1000003,7,17),(1000033,11,19))
SECTORS=(77,141,197,201,204,205)
TOTAL=4745


def sector(k):
    return sum(1<<i for i,v in enumerate(k) if v>0)


def ordering(k,masters,targets):
    sec=sector(k)
    return (1 if k in masters else 0,-sec.bit_count(),sec,
            1 if k in targets else 0,-sum(abs(v) for v in k),k)


def advance(row,order,masters,lookup,eliminate,normalize):
    """Triangular insertion. Protect every proposed master."""
    row=dict(row)
    while row:
        k=min(row,key=order)
        if k in masters:
            return "relation",None,row
        pivot=lookup(k)
        if pivot is None:
            return "pivot",k,normalize(row,k)
        eliminate(row,k,pivot)
    return "dependent",None,{}


def normal_form(row,order,lookup,eliminate):
    row=dict(row);out={}
    while row:
        k=min(row,key=order)
        pivot=lookup(k)
        if pivot is None:
            out[k]=row.pop(k)
        else:
            eliminate(row,k,pivot)
    return out


def chain(prev,i,kind,key,sha):
    return digest([prev,i,kind,key,sha])


def open_checkpoint(path,fp):
    db=sqlite3.connect(path,timeout=5)
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA journal_mode=DELETE")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS meta(fp TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS steps(i INTEGER PRIMARY KEY, kind TEXT NOT NULL, key TEXT UNIQUE, blob BLOB NOT NULL, sha TEXT NOT NULL, chain TEXT NOT NULL)")
        saved=db.execute("SELECT fp FROM meta").fetchall()
        if not saved:db.execute("INSERT INTO meta VALUES(?)",(fp,))
        else:require(saved==[(fp,)],"Checkpoint fingerprint mismatch")
    return db


def verify_prefix(db,fp,total):
    previous=fp;done=0;keys={};relations=0
    for i,kind,key,blob,sha,c in db.execute("SELECT i,kind,key,blob,sha,chain FROM steps ORDER BY i"):
        require(i==done and i<total and kind in ("pivot","dependent","relation")
                and (key is not None)==(kind=="pivot"),"Checkpoint step scope")
        require(hashlib.sha256(blob).hexdigest()==sha and chain(previous,i,kind,key,sha)==c,"Checkpoint checksum")
        if key is not None:
            k=tuple(json.loads(key));require(len(k)==12 and k not in keys,"Checkpoint key")
            keys[k]=i
        relations+=kind=="relation"
        previous=c;done+=1
    return done,previous,keys,relations


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_stage5_vp05_203_uv_exact_unit as unit
    from examples import three_loop_stage5_vp05_203_uv_unit_arithmetic as arithmetic
    from examples import three_loop_stage5_vp05_203_independent_audit_flint as native
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    if sys.platform=="win32":
        q=subprocess.run(["wsl.exe","--","pgrep","-x","kira"],capture_output=True,timeout=30)
        require(q.returncode==1 and not q.stdout and not q.stderr,"Check live Kira")
    w.j.check_host()
    a=arithmetic.install(native.native_preflight())
    path=link.ROOT/"vp05_stage5_205_exact_system"/"report_1798421539104446300.json"
    report=link.load_pin(path,SHA)
    require(report["status"]=="VP05_205_EXACT_SYSTEM_PREPARED_NOT_PROOF" and report["modular_replay_verified"]
            and len(report["scalar_proofs"])==3 and all(x["rule"] is not None for x in report["scalar_proofs"])
            and all(x["candidate_only"]==8 for x in report["screens"]),"Input scope")
    pins=dict(report["evidence"]);pins[str(path)]=SHA
    for x in report["systems"]:pins[x["path"]]=x["sha256"]
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    targets={tuple(x["target"]) for x in report["screens"][0]["targets"]}
    require(len(masters)==63 and len(targets)==8 and not targets&masters,"Target scope")
    records=[];seen=set()
    for sec in SECTORS:
        item=next(x for x in report["systems"] if x["sector"]==sec)
        data=link.load_pin(Path(item["path"]),item["sha256"])
        require(data["sector"]==sec and len(data["rows"])==item["rows"],"System scope")
        for rec in data["rows"]:
            ref=(tuple(rec["seed"]),tuple(rec["derivative"]))
            require(ref not in seen and sector(ref[0])==sec,"Source reference")
            seen.add(ref);records.append((sec,rec))
    require(len(records)==TOTAL,"Source inventory")
    # Process lower blocks before the five-denominator block. The full row
    # (including lower terms) always participates in exact elimination.
    order=lru_cache(maxsize=65536)(lambda k:ordering(k,masters,targets))
    coeff=lru_cache(maxsize=8192)(lambda s:a.native(parse(s)))
    def decode_row(items):
        r={tuple(k):coeff(v) for k,v in items}
        require(len(r)==len(items) and all(x[0]!=0 for x in r.values()),"Source row")
        return r
    fp=digest(dict(report=SHA,pins={x["path"]:x["sha256"] for x in report["systems"]},
        code=file_hash(__file__),arithmetic=file_hash(arithmetic.__file__),unit=file_hash(unit.__file__),
        native=file_hash(native.__file__),flint=a.version,masters=sorted(masters),targets=sorted(targets),
        order=list(SECTORS),rows=TOTAL))
    dest=link.ROOT/"vp05_stage5_205_exact_reduce";dest.mkdir(exist_ok=True)
    ck=dest/f"checkpoint_{fp}.sqlite3"
    with closing(open_checkpoint(ck,fp)) as db:
        done,previous,keys,relations=verify_prefix(db,fp,TOTAL)
        @lru_cache(maxsize=128)
        def pivot_at(i):
            key,blob,sha=db.execute("SELECT key,blob,sha FROM steps WHERE i=? AND kind='pivot'",(i,)).fetchone()
            k=tuple(json.loads(key));row=unit.unpack(a,blob,sha)
            require(row[k][0]==row[k][1] and k not in masters
                    and all(order(k)<=order(j) for j in row),"Exact pivot structure")
            return row
        def lookup(k):
            i=keys.get(k)
            return pivot_at(i) if i is not None else None
        def eliminate(row,k,piv):unit.eliminate_step(a,row,k,piv)
        def normalize(row,k):return unit.normalize(a,row,k)
        print("VP05_205_EXACT_PROGRESS",json.dumps(dict(done=done,total=TOTAL,pivots=len(keys),relations=relations,checkpoint=str(ck))),flush=True)
        start=time.monotonic()
        for i in range(done,TOTAL):
            sec,rec=records[i]
            kind,key,row=advance(decode_row(rec["row"]),order,masters,lookup,eliminate,normalize)
            blob,sha=unit.pack(row)
            key_text=json.dumps(key,separators=(",",":")) if key is not None else None
            chainval=chain(previous,i,kind,key_text,sha)
            with db:
                db.execute("INSERT INTO steps VALUES(?,?,?,?,?,?)",(i,kind,key_text,blob,sha,chainval))
            previous=chainval
            if key is not None:keys[key]=i
            relations+=kind=="relation"
            if (i+1)%25==0 or i+1==TOTAL:
                w.j.check_host()
                print("VP05_205_EXACT_PROGRESS",json.dumps(dict(done=i+1,total=TOTAL,sector=sec,
                      pivots=len(keys),relations=relations,elapsed_s=round(time.monotonic()-start,2))),flush=True)
        reductions=[];samples=[]
        expected=[{tuple(t["target"]):{tuple(k):c for k,c in t["remainder"]} for t in screen["targets"]} for screen in report["screens"]]
        for k in sorted(targets):
            row=normal_form({k:(a.one,a.one)},order,lookup,eliminate)
            exact=native.canonical_row(a,row)
            candidate_only=set(row)<=masters
            reductions.append(dict(target=k,remainder=exact,candidate_only=candidate_only))
            checks=[]
            for n,pt in enumerate(POINTS):
                try:
                    p,d,z=pt
                    q={j:c for j,v in row.items() if (c:=unit.field_value(v,(p,z,d)))}
                    checks.append(q==expected[n][k])
                except (ValueError,ZeroDivisionError):checks.append(None)
            samples.append(dict(target=k,matches=checks))
            print("VP05_205_EXACT_TARGET",json.dumps(dict(target=k,candidate_only=candidate_only,terms=len(row),samples=checks)),flush=True)
        completed=sum(x["candidate_only"] for x in reductions)
        final_done,final_chain,_,_=verify_prefix(db,fp,TOTAL)
        require(final_done==TOTAL and final_chain==previous,"Final checkpoint")
    w.b.r.check_pins(pins);w.j.check_host()
    result=dest/f"report_{time.time_ns()}.json"
    w.j.cov.save_report(result,dict(status=STATUS,done=TOTAL,total=TOTAL,pivots=len(keys),relations=relations,
        candidate_only=completed,reductions=reductions,samples=samples,checkpoint=str(ck),
        checkpoint_sha256=file_hash(ck),fingerprint=fp,source_chain=previous,evidence=pins,
        exact_construction_complete=completed==8,independent_audit_passed=False,
        conditional_on_pinned_substitutions=True,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(done=TOTAL,total=TOTAL,candidate_only=completed,relations=relations,path=str(result))),flush=True)


if __name__=="__main__":
    run()
