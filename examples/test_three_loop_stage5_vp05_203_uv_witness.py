import unittest
from examples.three_loop_stage5_vp05_203_uv_witness import step, roots, pack, unpack

class WitnessTests(unittest.TestCase):
    def test_replay_and_trace(self):
        m={(0,)};a=(1,);b=(2,);p=101
        expected={b:{b:1,a:100},a:{a:1,(0,):99}}
        active={}
        key,scale,deps=step({b:2,a:99},expected,active,m,lambda k:k,p)
        self.assertEqual((key,scale,deps),(b,51,[]))
        active[b]=3
        key,scale,deps=step({b:1,(0,):99},expected,active,m,lambda k:k,p)
        self.assertEqual((key,scale,deps),(a,1,[(3,1)]))
        active[a]=4
        self.assertEqual(step({b:1,(0,):99},expected,active,m,lambda k:k,p),(None,0,[]))
        self.assertEqual(roots(b,expected,lambda k:k,p),({(0,):2},{a,b}))
    def test_reject_pivot_mismatch_or_protected(self):
        with self.assertRaises(RuntimeError):step({(1,):1},{},{},{(0,)},lambda k:k,101)
        with self.assertRaises(RuntimeError):step({(0,):2},{},{},{(0,)},lambda k:k,101)
    def test_checksum(self):
        blob,sha=pack(5,(1,2),7,[(1,2)])
        self.assertEqual(unpack(5,blob,sha),((1,2),7,[[1,2]]))
        with self.assertRaises(RuntimeError):unpack(6,blob,sha)

if __name__=="__main__":unittest.main()
