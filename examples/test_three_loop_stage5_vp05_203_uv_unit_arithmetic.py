import unittest
from examples.three_loop_stage5_vp05_203_uv_unit_arithmetic import install,canonical,row_bits
from examples.test_three_loop_stage5_vp05_203_independent_audit_flint import Generic
from examples.three_loop_stage5_vp05_203_independent_audit import parse,F
from examples.three_loop_stage5_vp05_203_audit_flint_benchmark import test_arithmetic

def check(a):
    install(a)
    test_arithmetic(a,a.native,a.sympy)
    x=parse("(d+z)/(2*d-1)");y=parse("(z+1)/(2*d-1)")
    p=a.native(x);q=a.native(y)
    factor=a.one*(2**256+1)
    scaled=(p[0]*factor,p[1]*factor)
    assert canonical(a,scaled)==p
    assert a.sympy(a.add(scaled,q))==x+y
    assert a.sympy(a.multiply(scaled,q))==x*y
    assert row_bits({(1,):scaled})>256
    for pair in (p,q,a.add(scaled,q),a.multiply(scaled,q)):
        d=pair[1].to_dict()
        assert d[max(d)]==1
    current=p
    for _ in range(20):
        current=a.add(current,q)
        assert current[1].to_dict()[max(current[1].to_dict())]==1
    assert a.sympy(current)==x+20*y
    assert a.add(p,(-p[0],p[1]))[0]==0

class UnitTests(unittest.TestCase):
    def test_generic(self):check(Generic())
    def test_native(self):
        from examples.three_loop_stage5_vp05_203_independent_audit_flint import CanonicalNative
        try:a=CanonicalNative()
        except ImportError:self.skipTest("Native FLINT unavailable locally")
        check(a)

if __name__=="__main__":unittest.main()
