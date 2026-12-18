import tempfile,unittest
from pathlib import Path
from examples import three_loop_stage5_vp05_203_independent_audit_flint as f
from examples import three_loop_stage5_vp05_203_independent_audit as m
from examples import three_loop_stage5_vp05_203_audit_flint_benchmark as pilot
from examples import three_loop_stage5_vp05_203_independent_audit_fast as fast

class Generic(pilot.Arithmetic):
    def __init__(self):super().__init__(pilot.fast.R.one)
    def native(self,x):return x.numer,x.denom
    def sympy(self,p):return m.F.field.new(*p)

class FlintIntegrationTests(unittest.TestCase):
    def test_rational_arithmetic_and_serialization(self):
        a=Generic();pilot.test_arithmetic(a,a.native,a.sympy)
        k,h,q=(1,),(2,),(3,)
        row={k:a.native(m.F.one),h:a.native(m.parse("-d/(z+1)"))}
        r=f.native_pivot(a,k,row,lambda _:{q:a.native(m.parse("(z+1)/(d-1)"))})
        self.assertEqual(m.decode(f.canonical_row(a,r)),{q:m.parse("d/(d-1)")})
        self.assertFalse(a.project({k:a.native(m.F.one),h:a.native(-m.F.one)},lambda _:{q:a.native(m.F.one)}))
    def test_integral_exponent_coercion(self):
        # Float-like exponents can pass fraction-object equality but not text decode.
        class NativePoly:
            def __init__(self,terms):self.terms=terms
            def to_dict(self):return self.terms
        a=f.CanonicalNative.__new__(f.CanonicalNative)
        p=NativePoly({(3.0,1.0):m.QQ(2,3),(0.0,0.0):m.QQ(1)})
        d=NativePoly({(2.0,0.0):m.QQ(1),(0.0,0.0):m.QQ(1)})
        row={(0,):(p,d)}
        self.assertEqual(m.decode(f.canonical_row(a,row)),{(0,):m.parse("(2*d**3*z/3+1)/(d**2+1)")})
        self.assertTrue(all(type(e) is int for e in f.exact_exponents((2.0,7.0))))
        with self.assertRaises(RuntimeError):f.exact_exponents((1.5,0.0))
    def fixture(self,path):
        keys=[(1,),(2,),(3,),(4,)]
        original=path/"original.sqlite3";source=path/"fast.sqlite3";target=path/"flint.sqlite3"
        db=m.Ledger(original,"old");db.put("normal",0,keys[0],[]);db.close()
        prefix=fast.migrate(original,source,"old","fast",keys,1)
        db=m.Ledger(source,"fast");db.put("normal",1,keys[1],[[[9],"d"]]);db.put("normal",2,keys[2],[]);db.close()
        opts={"minimum":3,"oldfp":"old","fastfp":"fast","old_count":1,"old_prefix":prefix}
        return source,target,keys,opts
    def test_copy_resume_and_freeze(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst,keys,opts=self.fixture(Path(t))
            raw=src.read_bytes()
            n,sha=f.migrate_fast(src,dst,"flint",keys,**opts)
            self.assertEqual(n,3);self.assertEqual(src.read_bytes(),raw)
            db=m.Ledger(dst,"flint");self.assertEqual(db.count("normal",keys),3)
            db.put("normal",3,keys[3],[[[8],"z"]]);db.close()
            self.assertEqual(f.migrate_fast(src,dst,"flint",keys,**opts),(n,sha))
            self.assertEqual(src.read_bytes(),raw)
            db=m.Ledger(dst,"flint");self.assertEqual(db.count("normal",keys),4)
            with db.db:db.db.execute("UPDATE rows SET payload='[]' WHERE idx=1")
            db.close()
            with self.assertRaises(RuntimeError):f.migrate_fast(src,dst,"flint",keys,**opts)
            self.assertEqual(src.read_bytes(),raw)
    def test_bad_receipt_and_minimum(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst,keys,opts=self.fixture(Path(t))
            with self.assertRaises(RuntimeError):f.migrate_fast(src,dst,"flint",keys,**(opts|{"minimum":4}))
            with self.assertRaises(RuntimeError):f.migrate_fast(src,dst,"flint",keys,**(opts|{"old_prefix":"wrong"}))
            self.assertFalse(dst.exists())
    def test_source_added_after_migration_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst,keys,opts=self.fixture(Path(t))
            f.migrate_fast(src,dst,"flint",keys,**opts)
            db=m.Ledger(src,"fast");db.put("normal",3,keys[3],[]);db.close()
            with self.assertRaises(RuntimeError):f.migrate_fast(src,dst,"flint",keys,**opts)
    def test_failed_instance_frozen_guard(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst,keys,opts=self.fixture(Path(t))
            n,sha=f.migrate_fast(src,dst,"flint",keys,**opts)
            before=dst.read_bytes()
            self.assertEqual(f.check_failed_snapshot(dst,keys,n,"flint",sha,"fast"),sha)
            self.assertEqual(dst.read_bytes(),before)
            db=m.Ledger(dst,"flint");db.put("normal",3,keys[3],[]);db.close()
            with self.assertRaises(RuntimeError):f.check_failed_snapshot(dst,keys,n,"flint",sha,"fast")
    def test_source_phase_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            src,dst,keys,opts=self.fixture(Path(t))
            db=m.Ledger(src,"fast");db.put("source",0,(10,),[]);db.close()
            with self.assertRaises(RuntimeError):f.migrate_fast(src,dst,"flint",keys,**opts)
            self.assertFalse(dst.exists())

if __name__=="__main__":unittest.main()
