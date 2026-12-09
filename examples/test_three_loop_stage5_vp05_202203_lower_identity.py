import unittest
from examples import three_loop_stage5_vp05_202203_lower_identity as m
class LowerIdentityTest(unittest.TestCase):
    def test_substitution(self):
        a=(1,)*12;b=(0,)*12
        checks=[[{"target":list(a),"remainder":[[list(a),3],[list(b),2]]}]]*2
        result=m.apply(checks,{a:{b:m.sp.S(2)}},{b})
        self.assertTrue(all(x[0]["candidate_only"] and x[0]["remainder"]==[[list(b),8]] for x in result))
    def test_unknown_retained(self):
        a=(1,)*12
        checks=[[{"target":list(a),"remainder":[[list(a),1]]}]]*2
        self.assertTrue(all(not x[0]["candidate_only"] for x in m.apply(checks,{},set())))
if __name__=="__main__":unittest.main()
