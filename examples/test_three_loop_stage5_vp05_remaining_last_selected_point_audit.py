import unittest
from examples.three_loop_stage5_vp05_remaining_last_selected_point_audit import *

class Tests(unittest.TestCase):
    def test_points(self):
        self.assertTrue(all(sp.isprime(p[0]) for p in AUDIT_POINTS))
        self.assertEqual(AUDIT_POINTS[0][1:],POINTS[0][1:])
        self.assertNotEqual(AUDIT_POINTS[0][0],POINTS[0][0])
        self.assertFalse(set(AUDIT_POINTS)&set(POINTS))
    def test_replay(self):
        pt=AUDIT_POINTS[1];p=pt[0];k=TARGETS[237][0];r=TARGETS[237][1];m=(0,)*12
        rows={2:{k:1,r:p-1},7:{r:1,m:p-2},11:{k:1,m:p-3}}
        e,ws,relations=evaluate_rows(pt,{m},{k,r},rows,[k,r])
        self.assertEqual([dict(w["remainder"]) for w in ws],[{m:2},{m:2}])
        self.assertEqual(e.relations,1)
        self.assertEqual(len(relations),1)
        self.assertEqual(dict(relations[0]["row"]),{m:p-1})
    def test_receipt_scope(self):
        sec=238;k=TARGETS[sec][0]
        q=dict(status=INPUT_STATUS,sector=sec,targets=[k],source_count=1,
               sources=[dict(index=0)],witnesses=[dict(point=n,target=k,weights=[[0,1]]) for n in range(2)])
        self.assertEqual(set(check_receipt(q,sec)),{0})
        q["witnesses"][0]["weights"]=[[0,1],[0,1]]
        with self.assertRaises(RuntimeError):check_receipt(q,sec)
