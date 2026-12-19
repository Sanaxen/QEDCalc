import unittest
from examples.three_loop_stage5_vp05_203_uv_certificate_cut import mod_expr,common_ancestry,cut_graph

class CutTests(unittest.TestCase):
    def test_point_order_and_rational(self):
        self.assertEqual(mod_expr("(d+z)/(2*d-1)",101,17,7),24*pow(13,-1,101)%101)
        self.assertEqual(mod_expr("z**3-d**2",101,17,7),(17**3-7**2)%101)
        with self.assertRaises(ValueError):mod_expr("1/(z-17)",101,17,7)
        with self.assertRaises(RuntimeError):mod_expr("foo(3)",101,17,7)
    def test_shared_ancestry(self):
        a=(1,);b=(2,)
        old={a:{"source":1,"deps":[]},b:{"source":2,"deps":[[list(a),5]]}}
        same={1:{"id":1},2:{"id":2}}
        self.assertEqual(common_ancestry(old,same,old,same),{a,b})
        self.assertEqual(common_ancestry(old,same,old,{1:{"id":1,"changed":1},2:{"id":2}}),set())
    def test_cut_shared_dependency(self):
        a=(1,);b=(2,);c=(3,);d=(4,)
        g={a:{"deps":[]},b:{"deps":[[list(a),1]]},c:{"deps":[[list(b),1]]},d:{"deps":[[list(c),1],[list(b),2]]}}
        roots,raw,reuse=cut_graph(g,lambda k:k==b)
        self.assertEqual((roots,raw,reuse),({d},{c,d},{b}))
        self.assertEqual(cut_graph(g,lambda k:False)[1],set(g))

if __name__=="__main__":unittest.main()
