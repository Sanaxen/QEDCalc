import tempfile,unittest
from pathlib import Path
from examples import three_loop_stage5_vp05_203_independent_audit_source_corrected as c
from examples import three_loop_stage5_vp05_203_independent_audit as m
from examples import three_loop_stage5_vp05_203_independent_audit_fast as fast

class CorrectedSourceTests(unittest.TestCase):
    def test_historical_coordinate_order(self):
        point=(1000003,17,7)
        self.assertEqual(c.historical_mod_value(m.parse("d"),point),7)
        self.assertEqual(c.historical_mod_value(m.parse("z"),point),17)
        # Asymmetric rational expression: direct exact substitution agrees.
        expr=(m.D-2*m.Z)/(m.D+m.Z+1)
        y=m.sympy.cancel(expr.subs({m.D:7,m.Z:17}))
        self.assertEqual(c.historical_mod_value(m.F.from_sympy(expr),point),int(y.p)*pow(int(y.q),-1,point[0])%point[0])
        self.assertNotEqual(c.historical_mod_value(m.parse("d"),point),m.mod_value(m.parse("d"),point))
    def test_corrected_rank_witness(self):
        # Actual failed 52nd-row scale and coefficient. Literal expression
        #  -z-4 is a synthetic illustration of the asymmetric specialization.
        p=1000003;point=(p,17,7);k=(2,);q=(1,)
        row={k:c.historical_mod_value(m.parse("-z-4"),point),q:1}
        node={"key":k,"deps":[],"scale":761907}
        self.assertEqual(row[k],999982)
        self.assertEqual(m.modular_rank_step(row,node,lambda _:None,lambda x:x,p)[k],1)
        with self.assertRaises(RuntimeError):
            m.modular_rank_step({k:m.mod_value(m.parse("-z-4"),point),q:1},node,lambda _:None,lambda x:x,p)
    def test_frozen_snapshot_no_mutation(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t);keys=[(1,),(2,)];mkeys=[(3,)]
            old=path/"old.sqlite3";frozen=path/"frozen.sqlite3"
            rec=m.Ledger(old,"old");rec.put("normal",0,keys[0],[]);rec.close()
            prefix=fast.migrate(old,frozen,"old","frozen",keys,1)
            rec=m.Ledger(frozen,"frozen")
            rec.put("normal",1,keys[1],[[[9],"d"]]);rec.put("source",0,mkeys[0],[[[3],1]])
            with rec.db:
                rec.db.execute("CREATE TABLE flint_migration (old_fp TEXT,new_fp TEXT,count INTEGER,prefix_sha TEXT)")
                rec.db.execute("INSERT INTO flint_migration VALUES (?,?,?,?)",("old","frozen",1,prefix))
            rec.close();before=frozen.read_bytes()
            opts=dict(total=2,old_source_count=1,retry_fp="frozen",prefix=prefix,old_count=1,fast_fp="old")
            with c.closing(fast.readonly(frozen)) as db:
                x=c.verify_frozen(db,keys,mkeys,**opts)
                self.assertEqual(len(x[0]),64);self.assertEqual(len(x[1]),64)
                with self.assertRaises(RuntimeError):c.verify_frozen(db,keys,mkeys,**(opts|{"total":1}))
            self.assertEqual(frozen.read_bytes(),before)
            # Corrected audit has its own new source-only DB.
            new=path/"source.sqlite3";rec=m.Ledger(new,"new")
            rec.put("source",0,mkeys[0],[[[3],1]]);rec.close()
            self.assertEqual(frozen.read_bytes(),before)
            rec=m.Ledger(frozen,"frozen")
            with rec.db:rec.db.execute("UPDATE rows SET payload='[]' WHERE phase='normal' AND idx=1")
            rec.close()
            with c.closing(fast.readonly(frozen)) as db:
                with self.assertRaises(RuntimeError):c.verify_frozen(db,keys,mkeys,**opts)

if __name__=="__main__":unittest.main()
