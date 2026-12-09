import unittest
from examples import three_loop_stage5_vp05_parent204_coverage as m

class CoverageTest(unittest.TestCase):
    def test_replay(self):
        a,b,c=(1,),(2,),(3,)
        rules={a:{c:m.sp.S.One},b:{c:m.sp.Integer(2)}}
        self.assertEqual(m.replay({a:2,b:-1},rules),({},[]))
        self.assertEqual(m.replay({a:2,b:-1},{a:rules[a]}),({c:2},[b]))
    def test_conflict(self):
        rules={}
        m.add_rule(rules,(1,),{(2,):1})
        m.add_rule(rules,(1,),{(2,):1,(3,):0})
        with self.assertRaises(ValueError):
            m.add_rule(rules,(1,),{(2,):2})
    def test_envelope(self):
        self.assertEqual(sum(1 for _ in m.shell.boundary.envelope(204,8,6,2)),45045)
        self.assertEqual(m.sector(m.shell.BASE),204)

if __name__=="__main__":unittest.main()
