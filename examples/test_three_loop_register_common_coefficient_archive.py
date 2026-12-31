"""Reviewed promotion preserves existing registration and exact receipt."""
import json
from pathlib import Path
import tempfile
import unittest
from examples import test_three_loop_exact_coefficient_archive as fixtures
from examples import three_loop_register_common_coefficient_archive as promotion
from three_loop import exact_coefficient_archive as archive


class CommonPromotionTests(unittest.TestCase):
    def test_promotion_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            job,basis,definition,report=fixtures.CommonArchiveTests().fixture(tmp)
            raw=archive.compact(report)
            dest,m=archive.materialize(raw,archive.sha(raw),basis,job.masters,definition,Path(tmp)/"candidate")
            mraw=(dest/"manifest.json").read_bytes()
            candidate={x["path"]:(dest/x["path"]).read_bytes() for x in m["files"]}
            existing={"diagram":"OLD","coefficient_slots":1}
            index={"registered_diagrams":1,"registered_slots":1,"diagram_count":2,"coefficient_slots":3,
                   "entries":[existing]}
            files=promotion.promotion_files(candidate,m,index,raw,mraw)
            updated=json.loads(files[promotion.batch.REGISTRY.as_posix()])
            self.assertEqual((updated["registered_diagrams"],updated["registered_slots"]),(2,3))
            self.assertIn(existing,updated["entries"])
            obj=json.loads(files["data/three_loop_master_coefficients/T01.json"])
            self.assertEqual(obj["status"],promotion.STATUS)
            self.assertTrue(obj["registry_promoted"])
            self.assertEqual(archive.compact(obj["common_report"]),raw)
            with self.assertRaises(ValueError):
                promotion.promotion_files(candidate,m,updated,raw,mraw)
            candidate["T01.md"]=b"tampered"
            with self.assertRaises(ValueError):
                promotion.promotion_files(candidate,m,index,raw,mraw)


if __name__=="__main__":
    unittest.main()
