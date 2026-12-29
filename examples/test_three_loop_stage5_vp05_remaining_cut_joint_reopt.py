import unittest
from examples import three_loop_stage5_vp05_remaining_cut_joint_reopt as m


class JointReoptTests(unittest.TestCase):
    def test_alternative_cut_lift_cancels_lower(self):
        # Two cut lifts of the same query; the second creates a lower
        # identity when the first top pivot is eliminated.
        pt=m.POINTS[0];p=pt[0]
        t=(0,1,2,1,0,1,1,1,0,0,0,0)
        master=(0,1,1,1,0,1,1,1,0,0,0,0)
        l=(0,1,0,1,0,1,1,1,0,0,0,0)
        lowmaster=(0,1,0,1,0,1,1,1,-1,0,0,0)
        e=m.Coupled(pt,{master,lowmaster},set())
        rows=[{t:1,master:p-1,l:p-1},{t:1,master:p-1,lowmaster:p-2}]
        e.insert(rows[0],0)
        self.assertEqual(e.form({t:1})[0],{master:1,l:1})
        e.insert(rows[1],1)
        form,weights=m.joint_form(e,{t:1},rows)
        self.assertEqual(form,{master:1,lowmaster:2})
        self.assertEqual(e.relations,0)
        self.assertTrue(weights)

    def test_joint_replay_rejects_corrupt_source(self):
        pt=m.POINTS[0];p=pt[0]
        t=(0,1,2,1,0,1,1,1,0,0,0,0)
        k=(0,1,1,1,0,1,1,1,0,0,0,0)
        e=m.Coupled(pt,{k},set())
        e.insert({t:1,k:p-1},0)
        with self.assertRaises((RuntimeError,ValueError,AssertionError)):
            m.joint_form(e,{t:1},[{t:1,k:p-2}])

    def test_candidate_relation_not_discarded(self):
        pt=m.POINTS[0];p=pt[0]
        t=(0,1,2,1,0,1,1,1,0,0,0,0)
        k=(0,1,1,1,0,1,1,1,0,0,0,0)
        e=m.Coupled(pt,{k},set())
        e.insert({t:1,k:p-1},0)
        e.insert({t:1,k:p-2},1)
        self.assertEqual(e.relations,1)


if __name__=="__main__":unittest.main()
