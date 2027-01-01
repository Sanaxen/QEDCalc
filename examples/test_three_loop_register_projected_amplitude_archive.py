"""Promotion keeps exact candidate recoverable and rejects receipt/file tampering."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from examples import three_loop_register_projected_amplitude_archive as p
from examples import test_three_loop_projected_amplitude_archive as fixtures


class ProjectionPromotionTest(unittest.TestCase):
    def test_q07_q47_direct_replay_before_c_registration(self):
        # Synthetic scalar source, real registered coordinate transformation.
        # This proves archive replay and tamper rejection, not the physical trace.
        from examples import three_loop_direct_family_batch as direct
        _,_,definitions,_,_=p.inv.load_scope(direct.ROOT)
        for g in ("Q07","Q47"):
            with self.subTest(diagram=g):
                sig,definition,topo,atoms,raw,reg,rules,mapped=direct.context(direct.ROOT,g)
                fp=p.core.digest(sig);field=p.core.ExactField(sig["symbols"],sig["points"])
                scalar=[{"powers":[0]*12,"rational":field.encode(field.exact(1))}]
                sc={"diagram":g,"fingerprint":fp,"rows":scalar,"rows_sha256":p.core.digest(scalar)}
                sb=p.formula.compact(sc)
                rows=[{"indices":sig["seed"],"rational":field.encode(field.exact(-1))}]
                cp={"diagram":g,"family":"Q07_full","fingerprint":fp,"rows":rows,"rows_sha256":p.core.digest(rows),"scalar_sha256":p.inv.sha(sb)}
                cb=p.formula.compact(cp)
                prep={"status":"DIRECT_FAMILY_DEMAND_READY","registry_promoted":False,"diagram":g,"signature":sig,
                      "fingerprint":fp,"canonical_projection_sha256":p.inv.sha(cb),"scalar_projection_sha256":p.inv.sha(sb),
                      "scalar_term_count":1,"canonical_target_count":1}
                obj={"diagram":g,"basis":sig["basis"],"sources":[{}]*4,"formal_input":sig["formal_input"],
                     "symbols":sig["symbols"],"points":sig["points"],"provenance":{"preparation_fingerprint":fp},
                     "sections":{"canonical":{"rows":rows},"scalar":{"coordinate":{"atoms":sig["scalar_atoms"]},
                     "rows":[{"indices":scalar[0]["powers"],"rational":scalar[0]["rational"]}]}}}
                raw=[b"",p.formula.compact(prep),cb,sb]
                with patch.object(p.batch,"registry",return_value={}):
                    p.review_direct_partner(direct.ROOT,obj,raw,field,definitions,topo)
                    obj["sections"]["scalar"]["rows"][0]["rational"]=field.encode(field.exact(2))
                    with self.assertRaises(ValueError):p.review_direct_partner(direct.ROOT,obj,raw,field,definitions,topo)

    def test_q22_q25_and_six_new_families_direct_replay_before_c_registration(self):
        # Synthetic scalar source, real registered coordinate transformation.
        # This proves archive replay and tamper rejection, not the physical trace.
        from examples import three_loop_direct_family_batch as direct
        _,_,definitions,_,_=p.inv.load_scope(direct.ROOT)
        for g in ("Q22","Q25","Q05","Q42","Q09","Q49","Q18","Q38","Q20","Q40","Q17","Q37","Q12","Q35"):
            with self.subTest(diagram=g):
                sig,definition,topo,atoms,raw,reg,rules,mapped=direct.context(direct.ROOT,g)
                fp=p.core.digest(sig);field=p.core.ExactField(sig["symbols"],sig["points"])
                scalar=[{"powers":[0]*12,"rational":field.encode(field.exact(1))}]
                sc={"diagram":g,"fingerprint":fp,"rows":scalar,"rows_sha256":p.core.digest(scalar)}
                sb=p.formula.compact(sc)
                rows=[{"indices":sig["seed"],"rational":field.encode(field.exact(-1))}]
                cp={"diagram":g,"family":sig["basis"]["family"],"fingerprint":fp,"rows":rows,"rows_sha256":p.core.digest(rows),"scalar_sha256":p.inv.sha(sb)}
                cb=p.formula.compact(cp)
                prep={"status":"DIRECT_FAMILY_DEMAND_READY","registry_promoted":False,"diagram":g,"signature":sig,
                      "fingerprint":fp,"canonical_projection_sha256":p.inv.sha(cb),"scalar_projection_sha256":p.inv.sha(sb),
                      "scalar_term_count":1,"canonical_target_count":1}
                obj={"diagram":g,"basis":sig["basis"],"sources":[{}]*4,"formal_input":sig["formal_input"],
                     "symbols":sig["symbols"],"points":sig["points"],"provenance":{"preparation_fingerprint":fp},
                     "sections":{"canonical":{"rows":rows},"scalar":{"coordinate":{"atoms":sig["scalar_atoms"]},
                     "rows":[{"indices":scalar[0]["powers"],"rational":scalar[0]["rational"]}]}}}
                raw=[b"",p.formula.compact(prep),cb,sb]
                with patch.object(p.batch,"registry",return_value={}):
                    p.review_direct_partner(direct.ROOT,obj,raw,field,definitions,topo)
                    obj["sections"]["scalar"]["rows"][0]["rational"]=field.encode(field.exact(2))
                    with self.assertRaises(ValueError):p.review_direct_partner(direct.ROOT,obj,raw,field,definitions,topo)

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
