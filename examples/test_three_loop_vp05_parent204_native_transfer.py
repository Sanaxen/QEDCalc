import unittest,time
from examples.three_loop_vp05_parent204_native_transfer import substitute
class Piv:
    index={5:None,3:None}
    def row(self,k,p):return {5:{5:1,3:2},3:{3:1,1:4}}[k]
class TestTransfer(unittest.TestCase):
    def test_lower_below_parent(self):
        self.assertEqual(substitute({9:1,5:1},Piv(),101,lambda k:True,time.monotonic()+5),({9:1,1:8},2,4))
    def test_protected(self):
        self.assertEqual(substitute({9:1,5:1},Piv(),101,lambda k:k!=3,time.monotonic()+5)[0],{9:1,3:99})
    def test_cap(self):
        with self.assertRaises(OverflowError):substitute({5:1},Piv(),101,lambda k:True,time.monotonic()+5,1)
if __name__=="__main__":unittest.main()
