import unittest
from examples import three_loop_stage5_vp05_202203_lower_integration as i
class IntegrationTests(unittest.TestCase):
    def test_substitution_cancels_and_introduces(self):
        a=(1,);b=(2,);c=(3,);d=(4,)
        before={a:2,b:3,d:1}
        after=i.apply(before,{a:{b:49,c:4}},101)
        self.assertEqual(after,{c:8,d:1})
        m=i.metrics(before,after,{d},{a})
        self.assertEqual((m["before"],m["after"],m["applied"]),(2,1,1))
        self.assertEqual(m["removed"],[[1],[2]])
        self.assertEqual(m["introduced"],[[3]])
    def test_zero_rule(self):
        self.assertEqual(i.apply({(1,):2},{(1,):{}},101),{})
if __name__=="__main__":unittest.main()
