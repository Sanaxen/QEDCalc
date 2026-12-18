"""Independent native polynomial arithmetic pilot. Read-only, never advances audit."""
import argparse
import hashlib
import json
import sqlite3
import sys
import time
from functools import lru_cache
from pathlib import Path
from examples import three_loop_stage5_vp05_203_independent_audit as m
from examples import three_loop_stage5_vp05_203_audit_fast_benchmark as fast

FP="474044eb2200c73a4ac09d11fb39cf0fb8a77af84a468abc4ff6a085dc943b6d"
DELTA_SHA="772c8b2d8637891dc67654b420a65b3de43848f8793c49800cd2d1213c02b4cb"

class Arithmetic:
    """Reduced rational pairs; backend polynomial operations must be exact."""
    def __init__(self, one):
        self.one=one
    def quotient(self,a,b):
        q,r=divmod(a,b)
        m.require(r==0,"Nonexact polynomial division")
        return q
    def reduce(self,n,d):
        m.require(d!=0,"Zero denominator")
        if n==0:return (n,self.one)
        g=n.gcd(d)
        return self.quotient(n,g),self.quotient(d,g)
    def multiply(self,a,b):
        n,d=a;u,v=b
        if n==0 or u==0:return (n*0,self.one)
        g=n.gcd(v);h=u.gcd(d)
        return self.quotient(n,g)*self.quotient(u,h),self.quotient(d,h)*self.quotient(v,g)
    def add(self,a,b):
        n,d=a;u,v=b
        if n==0:return b
        if u==0:return a
        g=d.gcd(v)
        d1=self.quotient(d,g);v1=self.quotient(v,g)
        return self.reduce(n*v1+u*d1,d1*v)
    def project(self,row,normal):
        # Binary sum bins: at most logarithmically many pending terms per output.
        bins={}
        for k,a in row.items():
            for h,b in normal(k).items():
                q=self.multiply(a,b)
                if q[0]==0:continue
                levels=bins.setdefault(h,[])
                i=0
                while i<len(levels) and levels[i] is not None:
                    q=self.add(levels[i],q);levels[i]=None;i+=1
                if i==len(levels):levels.append(q)
                else:levels[i]=q
        out={}
        for h,levels in bins.items():
            q=(self.one*0,self.one)
            for a in levels:
                if a is not None:q=self.add(q,a)
            if q[0]!=0:out[h]=q
        return out

class Native(Arithmetic):
    def __init__(self):
        import flint
        self.version=flint.__version__
        self.fmpq=flint.fmpq
        self.ctx=flint.fmpq_mpoly_ctx.get(("d","z"),"lex")
        super().__init__(self.ctx.from_dict({(0,0):1}))
    def poly(self,p):
        return self.ctx.from_dict({k:self.fmpq(int(v.numerator),int(v.denominator)) for k,v in p.items()})
    def native(self,x):
        return self.poly(x.numer),self.poly(x.denom)
    def sympy(self,x):
        def conv(p):
            return fast.R.from_dict({tuple(k):m.QQ(int(v.numerator),int(v.denominator)) for k,v in p.to_dict().items()})
        return m.F.field.new(conv(x[0]),conv(x[1]))
    def decode(self,rows):
        return {k:self.native(v) for k,v in fast.fast_decode(rows).items()}

def test_arithmetic(a,to_pair,to_field):
    vals=[m.parse(s) for s in ("0","1","-2/3","(d+z)/(2*d-1)","(2*d-1)/(d+z)","(d*z+1)/(d*z-1)","(d-z)/(z+1)")]
    for x in vals:
        for y in vals:
            p,q=to_pair(x),to_pair(y)
            m.require(to_field(a.multiply(p,q))==x*y,"Native multiply mismatch")
            m.require(to_field(a.add(p,q))==x+y,"Native add mismatch")
    row={1:vals[3],2:vals[4],3:vals[6]}
    dep={1:{7:vals[4],8:vals[5]},2:{7:-vals[3],9:vals[1]},3:{8:vals[2]}}
    want={}
    for k,v in row.items():m.add_scaled(want,dep[k],v)
    got=a.project({k:to_pair(v) for k,v in row.items()},lambda k:{h:to_pair(v) for h,v in dep[k].items()})
    m.require({k:to_field(v) for k,v in got.items()}==want,"Native projection mismatch")

def run(row_number):
    sys.setrecursionlimit(20000)
    a=Native()
    test_arithmetic(a,a.native,a.sympy)
    m.emit("VP05_FLINT_SMOKE",status="PASS",flint=a.version,sympy=m.sympy.__version__)
    root=Path("output")
    base=root/"vp05_stage5_203_coupled_exact"/("checkpoint_"+m.BASE_FP+".json")
    delta=root/"vp05_stage5_203_hybrid"/("checkpoint_"+m.DELTA_FP+".json")
    receipt=root/"vp05_stage5_203_hybrid"/"report_1797465071764375600.json"
    witness=root/"vp05_stage5_203_coupled_witness"/"report_1797119066104011500.json"
    m.require(m.file_hash(receipt)==m.REPORT_SHA and m.file_hash(witness)==m.WITNESS_SHA,"Report/witness pin")
    w=m.load(witness);masters={tuple(k) for k in w["masters"]}
    targets={tuple(x["target"]) for x in w["targets"]}|{tuple(k) for k in w["free_targets"]}
    def order(k):return (2 if k not in targets and k not in masters else 1 if k in targets else 0,k)
    e=m.load(base);p=e["payload"]
    m.require(m.digest(p)==e["sha256"]==m.BASE_SHA and p["fingerprint"]==m.BASE_FP and p["done"]==7209,"Base pin")
    piv=m.table(p["pivots"]);del p,e
    e=m.load(delta);p=e["payload"]
    m.require(m.digest(p)==e["sha256"]==DELTA_SHA and p["fingerprint"]==m.DELTA_FP and p["base_digest"]==m.BASE_SHA and p["done"]==m.N and p["active"] is None,"Delta pin")
    added=m.table(p["added"])
    m.require(len(piv)==7209 and len(added)==608 and not piv.keys()&added.keys(),"Pivot inventory")
    piv.update(added);del e,p,added
    keys=sorted(piv,key=order)
    path=root/"vp05_stage5_203_independent_audit_fast"/("checkpoint_"+FP+".sqlite3")
    m.require(path.is_file(),"Fast audit checkpoint missing")
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        m.require(db.execute("SELECT fp FROM meta").fetchall()==[(FP,)],"Fast ledger fingerprint")
        done=db.execute("SELECT count(*) FROM rows WHERE phase='normal'").fetchone()[0]
        m.require(1<=row_number<=done<=m.N,"Requested row not yet completed")
        k=keys[row_number-1]
        def read(h):
            rec=db.execute("SELECT idx,payload,sha FROM rows WHERE phase='normal' AND key=?",(json.dumps(h),)).fetchone()
            m.require(rec is not None and 0<=rec[0]<row_number and keys[rec[0]]==h and hashlib.sha256(rec[1].encode()).hexdigest()==rec[2],"Ledger row key/checksum")
            return json.loads(rec[1])
        m.emit("VP05_FLINT_START",row=row_number,key=k,input_terms=len(piv[k]),checkpoint=str(path),read_only=True)
        st=time.monotonic();decode_s=0.0
        @lru_cache(maxsize=64)
        def normal(h):
            nonlocal decode_s
            if h not in piv:return {h:(a.one,a.one)}
            t=time.monotonic();r=a.decode(read(h));decode_s+=time.monotonic()-t
            return r
        t=time.monotonic();row=a.decode(list(piv[k].items()));decode_s+=time.monotonic()-t
        m.require(a.sympy(row.pop(k))==m.F.one,"Pivot unit")
        out=a.project({h:(-v[0],v[1]) for h,v in row.items()},normal)
        elapsed=time.monotonic()-st
        m.emit("VP05_FLINT_PROJECT",row=row_number,terms=len(out),elapsed_s=elapsed,decode_s=decode_s)
        t=time.monotonic()
        got={h:a.sympy(v) for h,v in out.items()}
        m.require(got==m.decode(read(k)),"Native exact reference mismatch")
        m.emit("VP05_FLINT_RESULT",status="FLINT_EXACT_MATCH_NOT_PROOF",row=row_number,terms=len(out),project_s=elapsed,decode_s=decode_s,reference_s=time.monotonic()-t,elapsed_s=time.monotonic()-st,read_only=True)
    finally:db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--row",type=int,default=3059)
    p.add_argument("--smoke-only",action="store_true")
    args=p.parse_args()
    if args.smoke_only:
        a=Native();test_arithmetic(a,a.native,a.sympy)
        m.emit("VP05_FLINT_SMOKE",status="PASS",flint=a.version)
    else:run(args.row)
