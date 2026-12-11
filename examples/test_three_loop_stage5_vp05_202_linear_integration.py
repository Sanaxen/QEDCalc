import unittest
from examples.three_loop_stage5_vp05_202_linear_integration import substitute
class IntegrationTests(unittest.TestCase):
    def test_cancellation(self):
        self.assertEqual(substitute({"x":2,"m":3},{"x":{"m":2,"n":1}},7),{"n":2})
    def test_preserve(self):
        self.assertEqual(substitute({"x":1,"y":3},{"x":{"m":2}},7),{"m":2,"y":3})
