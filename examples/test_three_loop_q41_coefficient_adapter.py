"""Prepared Q41 input and unbounded native guard tests."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sympy as sp
from examples import three_loop_q41_coefficient_adapter as q41
from examples import three_loop_stage5_vp05_native_resource_guard as guard
from three_loop import exact_master_coefficient_api as core


class Q41AdapterTests(unittest.TestCase):
    def test_native_exact_decode_and_tamper(self):
        field=core.ExactField(("d","m","z"),((101,7,3,5),(103,9,5,7),(107,11,7,9)))
        d,m,z=sp.symbols("d m z")
        value=field.exact((d+z)/m)
        rows=[{"indices":[1]*12,"rational":field.encode(value)}]
        obj={"diagram":"Q41","fingerprint":"test","source_scope":"Q41 own projected scalar numerator",
             "rows":rows,"rows_sha256":core.digest(rows)}
        raw=json.dumps(obj).encode()
        self.assertEqual(q41.decode_native(raw,q41.inv.sha(raw),"test",field,1),
                         [((1,)*12,value.as_expr())])
        with self.assertRaises(ValueError):
            q41.decode_native(raw,"0"*64,"test",field,1)
        with self.assertRaises(ValueError):
            q41.decode_native(raw,q41.inv.sha(raw),"wrong",field,1)
        obj["rows"][0]["indices"][0]=2
        modified=json.dumps(obj).encode()
        with self.assertRaises(ValueError):
            q41.decode_native(modified,q41.inv.sha(modified),"test",field,1)

    def test_missing_and_wrong_receipt_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertEqual(q41.preflight(root,False)["status"],"BLOCKED_MISSING_INPUT")
        with self.assertRaises(ValueError):
            q41.receipt(b"{}")

    def test_approved_preparation_reuse_without_trace(self):
        from examples import three_loop_q41_coefficient_prepare as prep
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/q41.REPORT
            path.parent.mkdir(parents=True)
            path.write_bytes(b"receipt")
            obj={"status":"Q41_DEMAND_COVERED_NOT_COEFFICIENT_PROOF","native_count":910,
                 "canonical_target_count":944,"signature":{"test":True}}
            with patch.object(q41,"receipt",return_value=obj),patch.object(q41,"verify_sources") as check:
                self.assertEqual(prep.main(root),0)
                check.assert_called_once_with(root,obj["signature"])

    def test_unlimited_time_keeps_resource_guards(self):
        ample={"commit_available":4*1024**3}
        self.assertIsNone(guard.reason(ample,100_000_000_000,999999999,None))
        self.assertEqual(guard.reason(ample,100_000_000_000,7200,7200),"time_ceiling")
        self.assertEqual(guard.reason(ample,49_999_999_999,10,None),"disk_reserve")
        self.assertEqual(guard.reason({"commit_available":1},100_000_000_000,10,None),"commit_reserve")


if __name__=="__main__":
    unittest.main()
