import unittest
from examples import three_loop_stage5_vp05_parent204_shell03 as m
class TestReuse(unittest.TestCase):
    def test_saved_substitution(self):
        p,s,f,sp=m.p,m.s,m.f,m.sp
        lower=f.scalar(200);cand={s.BASE,f.a.CAND}
        raw={lower:sp.Integer(2),s.BASE:sp.Integer(4)}
        rec={"raw":p.encode(raw),"analytic":p.encode({lower:sp.Integer(5)}),
             "substituted":p.encode({f.a.CAND:sp.Integer(10),s.BASE:sp.Integer(4)}),"blocked":[]}
        self.assertEqual(m.replay_saved(rec,cand),p.decode(rec["substituted"]))
        rec["analytic"]=p.encode({lower:sp.Integer(6)})
        with self.assertRaises(Exception):m.replay_saved(rec,cand)
    def test_decode(self):
        k=list(m.s.BASE)
        with self.assertRaises(Exception):m.checked_decode([[k,"1"],[k,"2"]])
        with self.assertRaises(Exception):m.checked_decode([[k,"0"]])
        self.assertEqual(m.checked_decode([[k,"0"]],True),{tuple(k):0})
