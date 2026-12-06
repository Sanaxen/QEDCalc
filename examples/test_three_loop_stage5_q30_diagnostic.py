import unittest
from examples.three_loop_stage5_q30_diagnostic import classify
class DifferenceTests(unittest.TestCase):
    def test_relations(self):
        for actual,relation in [({1,2},"EQUAL"),({1},"STRICT_SUBSET"),({1,2,3},"STRICT_SUPERSET"),({1,3},"MIXED")]:
            with self.subTest(relation=relation):
                d=classify({1,2},actual)
                self.assertEqual(d["relation"],relation)
                self.assertEqual(d["missing"],sorted({1,2}-actual))
                self.assertEqual(d["extra"],sorted(actual-{1,2}))
