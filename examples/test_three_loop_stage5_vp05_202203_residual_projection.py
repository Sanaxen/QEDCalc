import unittest
from examples.three_loop_stage5_vp05_202203_residual_projection import eliminate
class ProjectionTests(unittest.TestCase):
    def test_cancellation(self):
        a,b,c=(1,),(2,),(3,)
        rows=[{a:1,b:2},{a:1,c:3}]
        rank,rel=eliminate(rows,{a},101)
        self.assertEqual(rank,1)
        self.assertEqual(rel,[({b:99,c:3},{0:100,1:1})])
        self.assertEqual(eliminate(rows,{a,b,c},101)[0],2)
    def test_zero_image(self):
        self.assertEqual(eliminate([{},{}],set(),101),(0,[({},{0:1}),({},{1:1})]))
