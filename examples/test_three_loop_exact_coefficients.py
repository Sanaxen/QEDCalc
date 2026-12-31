"""Registered reference and plan regression tests."""
import unittest
import tempfile
from pathlib import Path
from examples import three_loop_exact_coefficients as batch
from three_loop import exact_master_coefficient_api as core


class CommonBatchTests(unittest.TestCase):
    def test_all72_plan_scope_and_default_skip(self):
        rows=batch.plan(batch.ROOT)
        self.assertEqual(len(rows),72)
        self.assertEqual(sum(r["slots"] for r in rows),5999)
        self.assertEqual(rows[0]["diagram"],"Q01")
        self.assertEqual(rows[0]["status"],"ALREADY_REGISTERED")
        self.assertIn(batch.plan(batch.ROOT,"Q41")[0]["status"],
                      ("BLOCKED_MISSING_INPUT","READY_PREFLIGHT_ONLY","BLOCKED_INPUT_RECEIPT_INVALID"))
        self.assertIsNotNone(batch.ADAPTERS["Q41"].build)
        self.assertIsNotNone(batch.ADAPTERS["Q01"].build)

    def test_actual_registered_reference_all60(self):
        families,_,_,cat,_=batch.inv.load_scope(batch.ROOT)
        keys=tuple(batch.inv.parse_key(x,"Q01_full") for x in
                   next(c for c in cat["families"] if c["family"]=="Q01_full")["masters"])
        a=batch.reference_q01(batch.ROOT,families["Q01_full"],keys,batch.registry(batch.ROOT))
        r=a["replay"]
        f=core.ExactField(r["signature"]["symbols"],r["signature"]["points"])
        for row in r["coefficients"]:
            value=f.decode(row["rational"])
            f.check(value,row["modular_residues"])
            self.assertTrue(value)
        self.assertEqual(len(r["coefficients"]),60)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/batch.Q01_ARCHIVE
            path.parent.mkdir(parents=True)
            path.write_bytes(batch.archive_bytes(batch.ROOT).replace(b"\n",b"\r\n"))
            self.assertEqual(batch.reference_q01(root,families["Q01_full"],keys,
                             batch.registry(batch.ROOT)),a)


if __name__=="__main__":
    unittest.main()
