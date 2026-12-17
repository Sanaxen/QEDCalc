import tempfile
import unittest
from unittest.mock import patch
import sqlite3
from pathlib import Path
from examples import three_loop_stage5_vp05_203_independent_audit as m

def k(i):return (i,)

class AuditTests(unittest.TestCase):
    def test_projection_exact_and_wrong_source(self):
        # y=d*x, z=(d+1)*y. Original rows may be different combos.
        x,y,z=map(k,range(3)); d=m.parse("d")
        nf={x:{x:m.F.one}}
        nf[y]=m.pivot_normal(y,{y:m.F.one,x:-d},nf.__getitem__)
        nf[z]=m.pivot_normal(z,{z:m.F.one,y:-d-m.F.one},nf.__getitem__)
        self.assertEqual(nf[z],{x:d*(d+1)})
        self.assertEqual(m.project({z:m.F.one,x:-d*(d+1)},nf.__getitem__),{})
        self.assertTrue(m.project({z:m.F.one,x:-d},nf.__getitem__))
    def test_exact_cancellation_and_empty(self):
        x,y=map(k,range(2))
        self.assertEqual(m.project({x:m.F.one,y:-m.F.one},lambda _: {x:m.F.one}),{})
        self.assertEqual(m.pivot_normal(y,{y:m.F.one},lambda _: {}),{})
    def test_modular_witness_rank_and_reject(self):
        x,y,z=map(k,range(3))
        a=m.modular_rank_step({y:2,x:3},{"key":y,"deps":[],"scale":4},None,lambda k:k,7)
        self.assertEqual(a,{y:1,x:5})
        # z+2y+x -> z+(1-2*5)x = z+5x mod7
        # Leading prior y must precede new lower key, so z is used as prior.
        node={"key":y,"deps":[(z,2)],"scale":1}
        b=m.modular_rank_step({z:2,y:1,x:1},node,lambda k:{z:1,x:5},lambda k:k,7)
        self.assertEqual(b,{y:1,x:5})
        with self.assertRaises(RuntimeError):
            m.modular_rank_step({z:2,y:1,x:1},{**node,"deps":[(z,3)]},lambda k:{z:1,x:5},lambda k:k,7)
        with self.assertRaises(RuntimeError):
            m.modular_rank_step({y:2,x:3},{"key":y,"deps":[],"scale":1},None,lambda k:k,7)
    def test_modular_exact_specialization(self):
        self.assertEqual(m.mod_value(m.parse("(d+z)/(2*d)"),(7,2,3)),3)
        with self.assertRaises(RuntimeError):
            m.mod_value(m.parse("1/(d-2)"),(7,2,3))
    def test_structural(self):
        x,y,z=map(k,range(3))
        s=m.structural({y:{y:"1",x:"d"},z:{z:"1",y:"1",x:"1"}},lambda k:k,{x})
        self.assertEqual(s["structural_free_columns"],1)
        self.assertEqual(s["sum_normal_width_bound"],2)
        with self.assertRaises(RuntimeError):
            m.structural({y:{y:"1",z:"1"}},lambda k:k,{x})
    def test_ledger_resume_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"a.sqlite3"
            a=m.Ledger(path,"fp")
            a.put("normal",0,k(2),[[[1],"d"]])
            a.db.close(); a=m.Ledger(path,"fp")
            self.assertEqual(a.count("normal",[k(2),k(3)]),1)
            self.assertEqual(a.get("normal",k(2)),[[[1],"d"]])
            with self.assertRaises(RuntimeError):m.Ledger(path,"other")
            with a.db:a.db.execute("UPDATE rows SET payload='[]'")
            with self.assertRaises(RuntimeError):a.count("normal",[k(2)])
            a.db.close()
    def test_failed_constructor_closes_connection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"a.sqlite3"
            init=m.Ledger(path,"fp")
            init.close()
            conn=sqlite3.connect(path)
            with patch.object(m.sqlite3,"connect",return_value=conn):
                with self.assertRaisesRegex(RuntimeError,"fingerprint"):
                    m.Ledger(path,"wrong")
            with self.assertRaises(sqlite3.ProgrammingError):
                conn.execute("SELECT 1")
            path.unlink()
    def test_duplicate_and_zero_rejected(self):
        with self.assertRaises(RuntimeError):m.decode([[k(1),"1"],[k(1),"2"]])
        with self.assertRaises(RuntimeError):m.decode([[k(1),"0"]])
        with self.assertRaises(RuntimeError):m.parse("f(d)")
    def test_table_inventory(self):
        with self.assertRaises(RuntimeError):m.table([[k(1),[[k(1),"1"]]],[k(1),[[k(1),"1"]]]])
        with self.assertRaises(RuntimeError):m.table([[k(1),[[k(1),"1"],[k(1),"2"]]]])

if __name__=="__main__":unittest.main()
