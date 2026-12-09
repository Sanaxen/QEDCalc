import unittest,time
from examples import three_loop_stage5_vp05_202203_parent_affine as m
class ParentAffineTest(unittest.TestCase):
    def test_resolve(self):
        a=(1,);b=(2,);c=(3,)
        self.assertEqual(m.resolve({a:2},{a:{b:m.sp.S.One}},{b}),{b:2})
        self.assertIsNone(m.resolve({c:1},{},{b}))
    def test_actual_linear_identity(self):
        props=m.m.old.build_family_spec("VP05_full").propagators
        base=(0,1,0,1,0,0,1,1,0,0,0,0)
        k=list(base);k[4]=-1;k=tuple(k)
        data=m.linear_basis(k,props)
        self.assertIsNotNone(data)
        rows=list(m.linear_images(k,base,props,time.monotonic()+60))
        self.assertTrue(any(row=={k:m.sp.S.One} for row,cert in rows))
if __name__=="__main__":unittest.main()
