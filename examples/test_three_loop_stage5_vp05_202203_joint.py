import unittest
from examples import three_loop_stage5_vp05_202203_joint as m
class JointTest(unittest.TestCase):
    def test_rank(self):
        mat=m.sp.zeros(12,3)
        for i in range(3):mat[i,i]=1
        masses=["m2"]*12
        self.assertEqual(m.classify(mat,masses,3),"zero")
        self.assertEqual(m.classify(mat,masses,7),"factorized")
        masses[1]="0"
        self.assertEqual(m.classify(mat,masses,7),"zero")
        self.assertEqual(m.classify(mat,masses,15),"other")
    def test_residuals(self):
        a=(1,)*12;b=(0,)*12
        checks=[[{"remainder":[[list(a),1],[list(b),3]]}],[{"remainder":[[list(b),2]]}]]
        self.assertEqual(dict(m.count_residuals(checks,{a})),{b:2})
if __name__=="__main__":unittest.main()
