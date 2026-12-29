import unittest
from examples.three_loop_stage5_vp05_remaining_237_238_symmetry_quotient import *

class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual([len(k) for k in TARGETS.values()],[4,1])
        for sec,ks in TARGETS.items():
            self.assertTrue(all(sector(k)==sec and eligible(k,{sec}) for k in ks))
        self.assertFalse(descendant(TARGETS[238][0],237))
    def test_focus_witness(self):
        t=TARGETS[237][0];m=(0,)*12;r=(2,0,1,1,0,1,1,0,0,0,0,0)
        e=Focus(POINTS[0],{m},{t,r})
        e.insert({t:1,r:e.p-1},0)
        e.insert({r:1,m:e.p-2},1)
        form,weights=e.form({t:1},True)
        self.assertEqual(form,{m:2})
        self.assertEqual(weights,{0:1,1:1})
    def test_receipt_fail_closed(self):
        with self.assertRaises(RuntimeError):
            checked_rules(dict(status="wrong"),set(),set())
    def test_symmetry(self):
        k=(2,0,1,1,0,1,1,0,0,0,0,0)
        Y=sp.symbols("Y0:12")
        other=(1,0,2,1,0,1,1,0,0,0,0,0)
        img,row=symmetry_row(k,[(0,2,1),(2,0,1),(3,3,1),(5,5,1),(6,6,1)],Y,Y)
        self.assertEqual(img,{other:F.one})
        self.assertEqual(row,{k:F.one,other:-F.one})
