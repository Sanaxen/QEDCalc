import unittest
from examples.three_loop_stage5_q30_refinement import subset
class SubsetTests(unittest.TestCase):
    def test_valid(self):
        a=set(range(64))
        self.assertEqual(subset(a,a-{10}),sorted(a-{10}))
    def test_extra(self):
        a=set(range(64))
        with self.assertRaises(ValueError):subset(a,(a-{1,2})|{200})
    def test_same(self):
        a=set(range(64))
        with self.assertRaises(ValueError):subset(a,a)
