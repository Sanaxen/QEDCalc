import unittest
from examples.three_loop_stage5_vp05_205_independent_audit import *
M=(1,0,1,1,0,0,1,1,0,0,0,0)
T=(2,)+M[1:]
N=(3,)+M[1:]

def subtract(row,k,p):
    c=row[k]
    for j,v in p.items():
        q=row.get(j,F.zero)-c*v
        if q:row[j]=q
        else:row.pop(j,None)


class Tests(unittest.TestCase):
    def test_prefix(self):
        d,z=F.gens
        order=lambda k:order_key(k,{M},{T})
        previous={N:{N:F.one,T:-F.one}}
        row={N:d,M:-z}
        self.assertEqual(replay_prefix(row,T,order,previous.get,subtract),{T:d,M:-z})
        with self.assertRaises(RuntimeError):replay_prefix(row,T,order,lambda k:None,subtract)

    def test_target_identity(self):
        d,z=F.gens
        order=lambda k:order_key(k,{M},{T})
        p={T:{T:F.one,M:-z/d}}
        self.assertTrue(exact_zero({T:F.one,M:-z/d},order,p.get,subtract))
        self.assertFalse(exact_zero({T:F.one,M:-z/d+1},order,p.get,subtract))
