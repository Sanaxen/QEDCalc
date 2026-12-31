import json
from pathlib import Path
import unittest
from examples import three_loop_q08_coefficient_adapter as q
from examples import three_loop_exact_coefficients as batch
from three_loop import exact_master_coefficient_api as core

class Q08CoefficientAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=q.inv.ROOT;data=root/"data/three_loop_coefficient_demands/Q08"
        cls.raw=(root/q.PIN).read_bytes()
        cls.prep,cls.canonical,cls.targets,cls.masters,_,_=q.review.approved(root,
             (data/"prepare_report.json").read_bytes(),(data/"canonical_projection.json").read_bytes())

    def test_actual_reduction_receipt(self):
        r=q.receipt(self.raw)
        self.assertTrue(r["coverage"]["closure"])
        self.assertEqual(r["coverage"]["resolved_target_count"],215)
        self.assertEqual(r["coverage"]["rule_count"]+r["coverage"]["zero_rule_count"],203)
        self.assertEqual(len(self.targets-self.masters),203)
        self.assertEqual(r["master_lists"][1]["missing"],[])
        with self.assertRaises(ValueError):
            q.receipt(self.raw+b" ")

    def test_direct_canonical_coefficients(self):
        sig=self.prep["signature"];field=core.ExactField(sig["symbols"],sig["points"])
        raw=q.direct_rows(self.canonical,field,self.targets)
        self.assertEqual(len(raw),207)
        for row in self.canonical["rows"]:
            key=tuple(row["indices"]);a,b=raw[key][0]
            self.assertEqual(b,1)
            self.assertEqual(field.exact(a),field.decode(row["rational"]))
        duplicate=dict(self.canonical,rows=self.canonical["rows"]+[self.canonical["rows"][0]])
        with self.assertRaises(ValueError):
            q.direct_rows(duplicate,field,self.targets)

    def test_common_batch_connection_and_missing_sources(self):
        self.assertIs(batch.ADAPTERS["Q08"].build,q.build)
        # Host may or may not have already executed the prepared reduction.
        result=q.preflight(batch.ROOT,False)
        self.assertIn(result["status"],("BLOCKED_MISSING_INPUT","READY_PREFLIGHT_ONLY","BLOCKED_INPUT_RECEIPT_INVALID"))

if __name__=="__main__":
    unittest.main()
