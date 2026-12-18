import tempfile,unittest,sqlite3,random
from pathlib import Path
from examples import three_loop_stage5_vp05_203_independent_audit_fast as a
from examples import three_loop_stage5_vp05_203_independent_audit as old

class FastTests(unittest.TestCase):
    def test_chunks_exact(self):
        rng=random.Random(131)
        for _ in range(12):
            raw={(i,):old.parse(f"({rng.randint(-5,5)}*d+1)/(z+{i+1})") for i in range(6)}
            normals={k:{(j,):old.parse(f"({rng.randint(-3,3)}*z+1)/(d+{j+1})") for j in range(4)} for k in raw}
            expect=old.project(raw,normals.__getitem__)
            self.assertEqual(a.grouped_project(raw,normals.__getitem__,group_cap=2,monomial_cap=10),expect)
            self.assertEqual(a.grouped_project(raw,normals.__getitem__),expect)
    def test_cancellation(self):
        x,y,z=(0,),(1,),(2,)
        c=old.parse("(d+z)/(d-z)")
        r={x:c,y:-c}
        self.assertEqual(a.grouped_project(r,lambda k:{z:old.F.one},group_cap=1),{})
    def test_migrate_then_resume(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"old.sqlite3";q=Path(t)/"new.sqlite3";keys=[(1,),(2,),(3,)]
            ledger=old.Ledger(p,"old")
            ledger.put("normal",0,keys[0],[[[9],"d"]])
            ledger.put("normal",1,keys[1],[])
            ledger.close()
            before=p.read_bytes()
            sha=a.migrate(p,q,"old","new",keys,2)
            self.assertEqual(p.read_bytes(),before)
            ledger=old.Ledger(q,"new")
            self.assertEqual(ledger.count("normal",keys),2)
            ledger.put("normal",2,keys[2],[[[9],"z"]]);ledger.close()
            self.assertEqual(a.migrate(p,q,"old","new",keys,2),sha)
            ledger=old.Ledger(q,"new")
            self.assertEqual(ledger.count("normal",keys),3)
            with ledger.db:ledger.db.execute("UPDATE rows SET payload='[]' WHERE idx=0")
            ledger.close()
            with self.assertRaises(RuntimeError):a.migrate(p,q,"old","new",keys,2)
            self.assertEqual(p.read_bytes(),before)
    def test_migration_rejects_wrong_count_fingerprint(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"a.sqlite3";q=Path(t)/"b.sqlite3";keys=[(1,)]
            ledger=old.Ledger(p,"old");ledger.put("normal",0,keys[0],[]);ledger.close()
            with self.assertRaises(RuntimeError):a.migrate(p,q,"wrong","new",keys,1)
            with self.assertRaises(RuntimeError):a.migrate(p,q,"old","new",keys,0)
            with self.assertRaises(RuntimeError):a.migrate(p,q,"old","new",[(2,)],1)
            self.assertFalse(q.exists())
    def test_fast_pivot(self):
        x,y=(0,),(1,)
        r={y:old.F.one,x:old.parse("-d/z")}
        self.assertEqual(a.fast_pivot(y,r,lambda h:{h:old.F.one}),{x:old.parse("d/z")})

if __name__=="__main__":unittest.main()
