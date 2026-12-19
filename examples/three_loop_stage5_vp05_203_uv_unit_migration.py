"""Read-only prefix migration of the frozen first UV exact checkpoint."""
import hashlib,json,os,sqlite3,time
from contextlib import closing
from examples.three_loop_stage5_vp05_203_independent_audit import require,emit

OLD_FP="4a8eac9923d0c5fe5b29ba69b4721332e3bfd42321ba6f849da2de143e69d143"
OLD_DONE=155

def readonly(path):
    require(path.is_file(),"Frozen checkout missing")
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)

def prefix_digest(db,count):
    finished=db.execute("SELECT idx,key FROM finished WHERE idx<? ORDER BY idx",(count,)).fetchall()
    require(len(finished)==count and all(i==idx for i,(idx,k) in enumerate(finished)),"Migration source prefix")
    pivots=[]
    for idx,key,blob,sha in db.execute("SELECT idx,key,payload,sha FROM pivots WHERE idx<? ORDER BY idx",(count,)):
        require(0<=idx<count and key==finished[idx][1] and hashlib.sha256(blob).hexdigest()==sha,"Migration payload checksum")
        pivots.append((idx,key,sha))
    require(len(pivots)==sum(k is not None for _,k in finished),"Migration pivot count")
    return hashlib.sha256(json.dumps([finished,pivots],separators=(",",":")).encode()).hexdigest()

def migrate(src,dst,newfp,oldfp=OLD_FP,count=OLD_DONE):
    require(src.resolve()!=dst.resolve() and newfp!=oldfp,"Migration path/fingerprint overlap")
    with closing(readonly(src)) as source:
        source.execute("BEGIN")
        require(source.execute("SELECT id,fp,done FROM meta").fetchall()==[(1,oldfp,count)],"Frozen ledger metadata")
        require(source.execute("SELECT count(*) FROM active").fetchone()[0]==0,"Frozen ledger active row")
        require(source.execute("SELECT count(*) FROM finished").fetchone()[0]==count,"Frozen ledger extra finished rows")
        require(source.execute("SELECT count(*) FROM pivots WHERE idx>=? OR idx<0",(count,)).fetchone()[0]==0,"Frozen ledger extra pivots")
        sha=prefix_digest(source,count)
        receipt=(oldfp,newfp,count,sha)
        if not dst.exists():
            tmp=dst.with_name(dst.name+f".{time.time_ns()}.tmp")
            try:
                with closing(sqlite3.connect(tmp)) as target:
                    source.backup(target)
                    require(prefix_digest(target,count)==sha,"Migration copy mismatch")
                    with target:
                        target.execute("UPDATE meta SET fp=? WHERE id=1",(newfp,))
                        target.execute("CREATE TABLE unit_migration (old_fp TEXT,new_fp TEXT,count INTEGER,prefix_sha TEXT)")
                        target.execute("INSERT INTO unit_migration VALUES (?,?,?,?)",receipt)
                require(not dst.exists(),"Concurrent checkpoint migration")
                os.rename(tmp,dst)
            finally:
                if tmp.exists():tmp.unlink()
        with closing(readonly(dst)) as target:
            target.execute("BEGIN")
            meta=target.execute("SELECT id,fp,done FROM meta").fetchall()
            require(len(meta)==1 and meta[0][0:2]==(1,newfp) and meta[0][2]>=count,"Migrated ledger metadata")
            require(target.execute("SELECT old_fp,new_fp,count,prefix_sha FROM unit_migration").fetchall()==[receipt],"Migration receipt")
            require(prefix_digest(target,count)==sha,"Migrated prefix changed")
        source.rollback()
    emit("VP05_UV_UNIT_MIGRATION",count=count,source=str(src),checkpoint=str(dst),prefix_sha256=sha,read_only_source=True)
    return sha
