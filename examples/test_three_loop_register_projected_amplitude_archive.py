"""Promotion keeps exact candidate recoverable and rejects receipt/file tampering."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from examples import three_loop_register_projected_amplitude_archive as p
from examples import test_three_loop_projected_amplitude_archive as fixtures


class ProjectionPromotionTest(unittest.TestCase):
    def test_reviewed_promotion(self):
        with TemporaryDirectory() as tmp:
            obj=fixtures.ProjectedAmplitudeArchiveTest()
            obj.setUp()
            source=obj.fixture(Path(tmp))
            source["basis"]["family"]="synthetic"
            source["fingerprint"]=p.core.digest({k:v for k,v in source.items() if k!="fingerprint"})
            dest,m=p.a.materialize(source,Path(tmp)/"out",volume_size=1)
            raw=(dest/"Q01.json").read_bytes()
            mr=(dest/"manifest.json").read_bytes()
            candidate={f["path"]:(dest/f["path"]).read_bytes() for f in m["files"]}
            with patch.dict(p.APPROVED,{"Q01":(p.inv.sha(raw),p.inv.sha(mr))}):
                files,entry=p.promotion_files(candidate,m,raw,mr)
                official=json.loads(files["data/three_loop_projected_amplitudes/Q01.json"])
                self.assertEqual(official["status"],p.STATUS)
                self.assertTrue(official["registry_promoted"])
                self.assertEqual(official["sections"],source["sections"])
                self.assertEqual(official["promotion"]["candidate_fingerprint"],source["fingerprint"])
                self.assertEqual(official["promotion"]["candidate_manifest"],m)
                self.assertEqual(entry["formula_roundtrip_matches"],4)
                self.assertEqual(official["fingerprint"],p.core.digest({k:v for k,v in official.items() if k!="fingerprint"}))
                with self.assertRaises(ValueError):
                    p.promotion_files(candidate,m,raw,mr+b" ")
                candidate["Q01.md"]=b"tampered"
                with self.assertRaises(ValueError):
                    p.promotion_files(candidate,m,raw,mr)


if __name__=="__main__":
    unittest.main()
