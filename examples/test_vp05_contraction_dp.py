import itertools, unittest, time
from examples.vp05_contraction_dp import Contractions, PAIRS, INDEX
from examples import three_loop_stage5_vp05_parent204_shell as s

class TestContractions(unittest.TestCase):
    def test_closed_forms(self):
        dp=Contractions()
        for n in range(1,8):
            m=[0]*15;m[INDEX[0,3]]=2*n
            expected=1
            for k in range(1,2*n,2):expected*=k
            self.assertEqual(dp.polynomial(PAIRS,tuple(m)),(((0,n,0,0),expected),))
        m=[0]*15;m[INDEX[0,1]]=2
        self.assertEqual(dp.polynomial(PAIRS,tuple(m)),(((1,0,0,0),1),))
    def test_loop_pair_adapter(self):
        from examples.vp05_contraction_dp import LOOP_PAIRS
        dp=Contractions()
        self.assertEqual(tuple(s.f.PAIRS),LOOP_PAIRS)
        self.assertEqual(dp.polynomial(LOOP_PAIRS,(0,)*12),(((0,0,0,0),1),))
        for k in LOOP_PAIRS:
            m=tuple(2 if x==k else 0 for x in LOOP_PAIRS)
            full=tuple(2 if x==k else 0 for x in PAIRS)
            self.assertEqual(dp.polynomial(LOOP_PAIRS,m),dp.polynomial(PAIRS,full))
        with self.assertRaises(ValueError):dp.polynomial(LOOP_PAIRS[:-1],(0,)*11)
        with self.assertRaises(ValueError):dp.polynomial(LOOP_PAIRS,(-1,)+(0,)*11)
        with self.assertRaises(ValueError):dp.polynomial(LOOP_PAIRS,(0.5,)+(0,)*11)
    def test_original_moment(self):
        f=s.f;props=s.old.build_family_spec("VP05_full").propagators
        deadline=time.monotonic()+120
        old=f.Reducer(props,200,deadline);new=s.Extended(props,200,deadline)
        for degree in range(4):
            for edges in itertools.combinations_with_replacement(range(len(f.PAIRS)),degree):
                mon=tuple(edges.count(i) for i in range(len(f.PAIRS)))
                for powers in ((1,1,1),(2,1,1)):
                    self.assertEqual(s.sp.cancel(old.moment(mon,powers)-new.moment(mon,powers)),0)
if __name__=="__main__":unittest.main()
