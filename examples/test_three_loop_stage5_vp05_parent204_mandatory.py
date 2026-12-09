import unittest
from examples import three_loop_stage5_vp05_parent204_mandatory as m

class MandatoryTest(unittest.TestCase):
    def test_projection(self):
        key=list(m.BASE);key[2]=2;key[5]=-1
        k=list(m.BASE);k[2]=2;k[4]=-1
        self.assertEqual(m.projected_terms(m.t+m.A,key),{tuple(k):1,m.BASE:1})
    def test_pinch(self):
        key=list(m.BASE);key[2]=2;key[5]=-1
        k=list(m.BASE);k[2]=2;k[3]=0
        self.assertEqual(m.projected_terms(m.B,key),{tuple(k):1})
    def test_undotted_reflection(self):
        uv=m.old.dot(1,2);uw=m.old.dot(0,1);vw=m.old.dot(0,2)
        for slot in (2,3,6,7):
            key=list(m.BASE);key[slot]=2;key[9]=-1
            expected=-uw/2 if slot in (2,3) else -vw/2
            self.assertEqual(m.reflect_linear(uv,tuple(key)),expected)
            projected=m.r.internal_average(m.reflect_linear(uv,tuple(key)))
            self.assertEqual(m.sp.cancel(projected-( -(m.r.m.uw if slot in (2,3) else m.r.m.vw)/2)),0)
            m.projected_terms(projected,tuple(key))
            with self.assertRaises(ValueError):
                m.reflect_linear(uv**2,tuple(key))
    def test_replay_requires_known_and_new_keys(self):
        base=m.BASE;master=m.MASTER
        k=list(base);k[7]=2;k[5]=-1;k=tuple(k)
        row={base:m.sp.Integer(-1),k:m.sp.S.One}
        rules={base:{base:m.sp.S.One}}
        _,unknown=m.cov.replay(row,rules)
        self.assertEqual(unknown,[k])
        m.cov.add_rule(rules,k,{base:m.sp.S.One})
        self.assertEqual(m.cov.replay(row,rules),({},[]))
    def test_unsupported(self):
        with self.assertRaises((ValueError,m.sp.PolynomialError)):
            m.projected_terms(1/m.t,m.BASE)
        with self.assertRaises(ValueError):
            m.projected_terms(m.t*m.A,m.BASE)

if __name__=="__main__":unittest.main()
