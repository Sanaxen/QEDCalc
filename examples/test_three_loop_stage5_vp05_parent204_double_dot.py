import unittest,itertools
from examples import three_loop_stage5_vp05_parent204_double_dot as m

class DoubleDotTest(unittest.TestCase):
    def test_classes(self):
        counts={"H":0,"K":0,"X":0}
        for i,j in itertools.combinations_with_replacement(m.SLOTS,2):
            key=list(m.m.BASE);key[i]+=1;key[j]+=1
            counts[m.classify(key)]+=1
        self.assertEqual(counts,{"H":4,"K":2,"X":4})
    def test_recurrence(self):
        rows,checks=m.recurrence(3)
        self.assertEqual(len(checks),4)
        self.assertTrue(all(x=="0" for c in checks for rr in c["identities"].values() for x in rr))
        self.assertEqual(rows[0]["K"],rows[0]["X"])
        self.assertEqual(rows[0]["K"],(0,0,1))
        self.assertEqual([rows[n]["X"][2] for n in range(4)],[1,4,16,64])
        self.assertEqual([rows[n]["K"][2] for n in range(4)],[1,-4,-16,-64])
        self.assertEqual([rows[n]["H"][2] for n in range(4)],[-m.sp.Rational(3,2),-2,-8,-32])
    def test_geometry(self):
        props=m.old.build_family_spec("VP05_full").propagators
        self.assertEqual(m.verify_permutations(props),24)
    def test_scope(self):
        with self.assertRaises(ValueError):m.recurrence(9)
        with self.assertRaises(ValueError):m.classify(m.m.BASE)

if __name__=="__main__":unittest.main()
