import unittest
from examples.three_loop_stage5_vp05_202_quadratic_integration import integrate
class QuadraticIntegrationTests(unittest.TestCase):
    def test_two_rules(self):
        a=(1,);b=(2,);m=(3,);c=(4,)
        group={"rank_after":3,"candidate_only_after":0,"rows":[{"target":list(k),"normal":[[list(k),1]]} for k in (a,b,c)]}
        result=integrate(group,{m},{a,b,c},{a:{m:2},b:{m:3}},7)
        self.assertEqual(result["rank_after"],1)
        self.assertEqual(result["candidate_only_after"],2)
        self.assertEqual(result["remaining_coordinates"],[[4]])
