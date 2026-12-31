"""Registered reference and plan regression tests."""
import unittest
import tempfile
from unittest.mock import patch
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
        entries=batch.registry(batch.ROOT)
        for g in ("Q41","Q08"):
            status=batch.plan(batch.ROOT,g)[0]["status"]
            if g in entries:
                self.assertEqual(status,"ALREADY_REGISTERED")
            else:
                self.assertIn(status,("BLOCKED_MISSING_INPUT","READY_PREFLIGHT_ONLY","BLOCKED_INPUT_RECEIPT_INVALID"))
        self.assertIsNotNone(batch.ADAPTERS["Q41"].build)
        self.assertIsNotNone(batch.ADAPTERS["Q01"].build)

    def test_registered_diagrams_skip_preflight(self):
        # Exercise the post-promotion path even in a local fixture where the
        # archive index has not caught up with the host's registered entries.
        _,diagrams,_,_,_=batch.inv.load_scope(batch.ROOT)
        for g in ("Q41","Q08"):
            basis=diagrams[g]
            entries={**batch.registry(batch.ROOT),g:{"diagram":g,"family":basis["family"],
                       "basis_id":basis["basis_id"],"coefficient_slots":basis["master_count"]}}
            def unexpected(*args):
                self.fail("registered diagram must not call preflight by default")
            original=batch.ADAPTERS[g]
            adapter=batch.DiagramAdapter(unexpected,original.build,original.verify)
            with patch.object(batch,"registry",return_value=entries),patch.dict(batch.ADAPTERS,{g:adapter}):
                self.assertEqual(batch.plan(batch.ROOT,g)[0]["status"],"ALREADY_REGISTERED")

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
