import unittest
from examples.three_loop_stage5_vp05_203_uv_exact_flint import (
    eliminate_step,normalize,remaining_sources,field_value,pack,unpack)
from examples.test_three_loop_stage5_vp05_203_independent_audit_flint import Generic
from examples.three_loop_stage5_vp05_203_independent_audit import F,parse
class ExactTests(unittest.TestCase):
    def test_dynamic_exact_elimination(self):
        a=Generic()
        k,h,m=(3,),(2,),(1,)
        row={k:a.native(parse("d")),h:a.native(parse("z"))}
        pivot={k:a.native(F.one),m:a.native(parse("1/(d+1)"))}
        eliminate_step(a,row,k,pivot)
        self.assertEqual({q:a.sympy(c) for q,c in row.items()},{h:parse("z"),m:parse("-d/(d+1)")})
        row=normalize(a,row,h)
        self.assertEqual({q:a.sympy(c) for q,c in row.items()},{h:F.one,m:parse("-d/(z*(d+1))")})
    def test_old_span_not_only_cut(self):
        a,b,c=(1,),(2,),(3,)
        old={a:{"source":1,"deps":[]},b:{"source":2,"deps":[[list(a),1]]}}
        new=old|{c:{"source":3,"deps":[[list(b),2]]}}
        s={1:{"id":1},2:{"id":2},3:{"id":3}}
        self.assertEqual(remaining_sources(old,new,{1:s[1],2:s[2]},s,{b,c},{a}),[s[3]])
        with self.assertRaises(RuntimeError):remaining_sources(old,new,{1:{"id":99},2:s[2]},s,{b,c},{a})
    def test_codec_and_native_point(self):
        from examples.three_loop_stage5_vp05_203_audit_flint_benchmark import Native
        try:a=Native()
        except ImportError:self.skipTest("Native FLINT unavailable locally")
        want={(1,):a.native(parse("(d+z)/(2*d-1)"))}
        blob,sha=pack(want);out=unpack(a,blob,sha)
        self.assertEqual(want,out)
        self.assertEqual(field_value(out[(1,)],(101,17,7)),24*pow(13,-1,101)%101)
        with self.assertRaises(RuntimeError):unpack(a,blob,"bad")
if __name__=="__main__":unittest.main()
