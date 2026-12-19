import unittest
from examples.three_loop_stage5_vp05_203_uv_focus import projection, insert, normal, digest

class UVTests(unittest.TestCase):
    def test_projection_cancellation(self):
        p={3:{3:1,1:100,2:99},4:{4:1,3:1,1:100,2:99},5:{5:1,3:2}}
        r=projection(p,{1,2},lambda k:k,101)
        self.assertEqual(r[3],(1,2))
        self.assertNotIn(4,r)
        self.assertEqual(r[5],(99,97))
    def test_incremental_target_reduction(self):
        p={4:{4:1,2:100,0:99}}
        m={0};order=lambda k:k
        k,r=insert({4:1,0:98},p,m,order,101)
        self.assertEqual((k,r),(2,{2:1,0:100}))
        self.assertNotIn(2,p)
        p[k]=r
        self.assertEqual(normal(2,p,order,101),{0:1})
        self.assertEqual(normal(4,p,order,101),{0:3})
    def test_protected_relation_not_inserted(self):
        self.assertEqual(insert({0:2},{},{0},lambda k:k,101),(None,{0:2}))
    def test_digest_tuple_list_normalization(self):
        self.assertEqual(digest([(1,2)]),digest([[1,2]]))

if __name__=="__main__":unittest.main()
