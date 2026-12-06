import unittest
from examples.three_loop_stage5_lbl02_refinement import subset
class SubsetTests(unittest.TestCase):
    def test_exact_subset(self):
        a=set(range(206))
        self.assertEqual(subset(a,a-{1,2}),sorted(a-{1,2}))
    def test_extra(self):
        a=set(range(206))
        with self.assertRaises(ValueError):subset(a,(a-{1,2,3})|{300})
    def test_equal(self):
        a=set(range(206))
        with self.assertRaises(ValueError):subset(a,a)
