"""Lossless report-to-formula candidate archive tests."""
import copy
import dataclasses
import json
from pathlib import Path
import tempfile
import unittest

from examples import test_three_loop_exact_master_coefficient_api as fixtures
from three_loop import exact_coefficient_archive as archive
from three_loop import exact_master_coefficient_api as core


class CommonArchiveTests(unittest.TestCase):
    def fixture(self, tmp):
        job=fixtures.CommonExactTests().fixture()
        basis={"family":job.family,"basis_id":job.basis_id,"diagram_ids":[job.diagram],
               "master_count":len(job.masters),"definition_sha256":"a"*64}
        definition={"basis_id":job.basis_id,"propagators":[{"momentum":"k","mass":"0"}]}
        job=dataclasses.replace(job,bindings={"basis":basis})
        report=core.run(job,tmp,progress=None)
        return job,basis,definition,report

    def test_exact_candidate_roundtrip_and_immutability(self):
        with tempfile.TemporaryDirectory() as tmp:
            job,basis,definition,report=self.fixture(tmp)
            raw=archive.compact(report)
            args=(raw,archive.sha(raw),basis,job.masters,definition,Path(tmp)/"candidate")
            dest,manifest=archive.materialize(*args,volume_size=1)
            self.assertEqual(manifest["formula_roundtrip_matches"],2)
            self.assertFalse(manifest["registry_promoted"])
            self.assertEqual(manifest["coefficient_count"],2)
            self.assertEqual(archive.compact(json.loads((dest/"T01.json").read_bytes())["common_report"]),raw)
            self.assertIn("N_{2}=0",(dest/"T01_0002_0002.md").read_text(encoding="utf-8"))
            self.assertEqual(archive.materialize(*args,volume_size=1),(dest,manifest))
            (dest/"T01.md").write_text("changed",encoding="utf-8")
            with self.assertRaises(ValueError):
                archive.materialize(*args,volume_size=1)

    def test_tampered_report_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            job,basis,definition,report=self.fixture(tmp)
            raw=archive.compact(report)
            with self.assertRaises(ValueError):
                archive.verify_report(raw,"b"*64,basis,job.masters)
            for mutation in ("claim","basis","residue","proof","status"):
                obj=copy.deepcopy(report)
                if mutation=="claim":
                    obj["independent_audits"][0]["claim_sha256"]="0"*64
                elif mutation=="basis":
                    obj["basis_id"]="wrong"
                elif mutation=="residue":
                    obj["coefficients"][0]["modular_residues"][0]+=1
                elif mutation=="proof":
                    obj["independent_ibp_identity_proof"]=True
                else:
                    obj["status"]="REGISTERED"
                raw=archive.compact(obj)
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                    archive.verify_report(raw,archive.sha(raw),basis,job.masters)

    def test_formula_multivariable_fraction_and_univariate(self):
        for symbols,terms in [(("epsilon","m","z"),[[[1,0,3],"-2/7"],[[0,0,3],"5"],[[2,1,0],"1"]]),
                              (("x",),[[[2],"3/4"],[[0],"-1"]])]:
            groups=archive.grouped(terms,len(symbols))
            lines=[]
            for key,values in groups.items():
                lines+=archive.group_formula("n",key,values,symbols[0])
            self.assertEqual(archive.parse_group_formula(lines,"n",symbols[0],len(symbols)),groups)


if __name__=="__main__":
    unittest.main()
