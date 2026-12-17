"""Read-only timing of a completed exact quotient row; no audit advancement."""
from functools import lru_cache
import hashlib,json,sqlite3,sys,time
from pathlib import Path
from examples import three_loop_stage5_vp05_203_independent_audit as m

FP="9188927defa09d469cd44a8f52913cef6c0a6c4f3fe15cc8135538bb6049f353"

def profile_row(k,piv,read,progress=lambda **x:None):
    stats={"input_decode_s":0.0,"dependency_read_s":0.0,"dependency_decode_s":0.0,
           "arithmetic_s":0.0,"encode_s":0.0,"dependency_reads":0,"coefficient_updates":0}
    @lru_cache(maxsize=64)
    def normal(h):
        if h not in piv:return {h:m.F.one}
        t=time.monotonic();r=read(h);stats["dependency_read_s"]+=time.monotonic()-t
        stats["dependency_reads"]+=1
        t=time.monotonic();q=m.decode(r);stats["dependency_decode_s"]+=time.monotonic()-t
        return q
    t=time.monotonic();row=m.decode(list(piv[k].items()));stats["input_decode_s"]=time.monotonic()-t
    m.require(row.get(k)==m.F.one,"Pivot unit")
    out={};last=time.monotonic()
    for h,v in row.items():
        if h==k:continue
        dep=normal(h);t=time.monotonic()
        m.add_scaled(out,dep,-v)
        stats["arithmetic_s"]+=time.monotonic()-t
        stats["coefficient_updates"]+=len(dep)
        if time.monotonic()-last>=30:
            progress(**stats,output_terms=len(out));last=time.monotonic()
    t=time.monotonic();encoded=m.encode(out);stats["encode_s"]=time.monotonic()-t
    expected=m.decode(read(k))
    m.require(out==expected,"Profile result does not match completed normal row")
    return stats,encoded

def run():
    sys.setrecursionlimit(20000)
    root=Path("output")
    base=root/"vp05_stage5_203_coupled_exact"/("checkpoint_"+m.BASE_FP+".json")
    delta=root/"vp05_stage5_203_hybrid"/("checkpoint_"+m.DELTA_FP+".json")
    receipt=root/"vp05_stage5_203_hybrid"/"report_1797465071764375600.json"
    witness=root/"vp05_stage5_203_coupled_witness"/"report_1797119066104011500.json"
    m.require(m.file_hash(receipt)==m.REPORT_SHA and m.file_hash(witness)==m.WITNESS_SHA,"Report/witness pin")
    w=m.load(witness);masters={tuple(k) for k in w["masters"]}
    targets={tuple(x["target"]) for x in w["targets"]}|{tuple(k) for k in w["free_targets"]}
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    env=m.load(base);p=env["payload"]
    m.require(m.digest(p)==env["sha256"]==m.BASE_SHA and p["done"]==7209,"Base pin")
    piv=m.table(p["pivots"]);del p,env
    env=m.load(delta);p=env["payload"]
    m.require(m.digest(p)==env["sha256"] and p["fingerprint"]==m.DELTA_FP and p["base_digest"]==m.BASE_SHA and p["done"]==m.N and p["active"] is None,"Delta integrity")
    delta_sha=env["sha256"];added=m.table(p["added"])
    m.require(not piv.keys()&added.keys() and len(piv)==7209 and len(added)==608,"Pivot inventory")
    piv.update(added);del p,env,added
    keys=sorted(piv,key=order)
    path=root/"vp05_stage5_203_independent_audit"/("checkpoint_"+FP+".sqlite3")
    m.require(path.is_file(),"Expected completed audit ledger missing")
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        m.require(db.execute("SELECT fp FROM meta").fetchall()==[(FP,)],"Audit fingerprint")
        done=db.execute("SELECT count(*) FROM rows WHERE phase='normal'").fetchone()[0]
        m.require(1<=done<=m.N,"Normal count")
        # Profile the last completed normal form; no production writes.
        k=keys[done-1]
        def read(h):
            rec=db.execute("SELECT payload,sha FROM rows WHERE phase='normal' AND key=?",(json.dumps(h),)).fetchone()
            m.require(rec is not None and hashlib.sha256(rec[0].encode()).hexdigest()==rec[1],"Profile ledger row checksum")
            return json.loads(rec[0])
        m.emit("VP05_AUDIT_PROFILE_START",done=done,key=k,input_terms=len(piv[k]),checkpoint=str(path),delta_payload_sha256=delta_sha)
        t=time.monotonic()
        stats,out=profile_row(k,piv,read,lambda **x:m.emit("VP05_AUDIT_PROFILE_PROGRESS",**x))
        m.emit("VP05_AUDIT_PROFILE_RESULT",status="PROFILE_EXACT_MATCH_NOT_PROOF",done=done,key=k,output_terms=len(out),elapsed_s=time.monotonic()-t,**stats)
    finally:
        db.close()

if __name__=="__main__":
    run()
