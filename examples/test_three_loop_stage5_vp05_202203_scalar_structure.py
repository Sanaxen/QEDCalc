import unittest
import symtable
import inspect
from examples import three_loop_stage5_vp05_202203_scalar_structure as m
class ScalarStructureTest(unittest.TestCase):
    def test_run_global_references(self):
        table=symtable.symtable(inspect.getsource(m.run),m.__file__,"exec")
        import builtins
        def check(scope):
            for symbol in scope.get_symbols():
                if symbol.is_global() and symbol.is_referenced():
                    self.assertTrue(symbol.get_name() in vars(m) or hasattr(builtins,symbol.get_name()),symbol.get_name())
            for child in scope.get_children():check(child)
        check(table.get_children()[0])
    def test_actual_geometry(self):
        props=m.m.old.build_family_spec("VP05_full").propagators
        for sec in (75,139):
            g=m.geometry(m.local.TARGETS[sec],props)
            self.assertEqual(g["rank"],3)
            self.assertEqual(len(g["relations"]),1)
            self.assertEqual(len(g["factors"]),1)
            self.assertTrue(g["factors"][0]["scalar_factorization"])
            self.assertEqual(g["factors"][0]["remaining_lines"],[1,2,4])
    def test_numerator_not_scalar_factor(self):
        props=m.m.old.build_family_spec("VP05_full").propagators
        k=list(m.local.TARGETS[75]);k[4]=-1
        self.assertFalse(m.geometry(k,props)["factors"][0]["scalar_factorization"])
if __name__=="__main__":unittest.main()
