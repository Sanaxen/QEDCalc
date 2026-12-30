"""Source-scope and synthetic artifact tests; never touch actual host outputs."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from examples import three_loop_coefficient_inventory as inv


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.families, cls.diagrams, cls.defs, cls.catalogue, cls.manifest = inv.load_scope(inv.ROOT)

    def test_registered_scope_and_formal_graphs(self):
        self.assertEqual((len(self.families), len(self.diagrams)), (45, 72))
        self.assertEqual(sum(x["master_count"] for x in self.diagrams.values()), 5999)
        self.assertEqual(sum(x["master_count"] for x in self.families.values()), 3849)
        self.assertEqual(self.diagrams["Q01"]["family"], self.diagrams["Q41"]["family"])
        self.assertEqual(self.diagrams["VP05"]["master_count"], 63)
        graphs = {r["id"]: r for r in inv.read_json(inv.ROOT / inv.TOPOLOGIES)["diagrams"]}
        self.assertTrue(all(inv.check_input(inv.ROOT, row, graphs[row["diagram_id"]])["status"]
                            == "MATCH" for row in self.manifest["files"]))

    def test_catalogue_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            (root / inv.CATALOGUE).write_bytes((inv.ROOT / inv.CATALOGUE).read_bytes() + b" ")
            (root / inv.DEFINITIONS).write_bytes((inv.ROOT / inv.DEFINITIONS).read_bytes())
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                inv.load_scope(root)

    def test_missing_q01_is_not_proof(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = inv.q01_inventory(root, self.catalogue, self.defs)
            self.assertEqual(out["status"], "HISTORICAL_ARTIFACTS_INCOMPLETE")
            self.assertIsNone(out["historical_coefficient_rows_matching_basis"])
            self.assertFalse(out["exact_replay_performed"])
            self.assertFalse((root / "output").exists())

    def test_native_sidecar_does_not_prove_registered_coordinates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "output").mkdir()
            (root / "output/3loop_q41_integral_indices.txt").write_text("I(0,0,0,0,0,0,0,0,0,0,0,0)")
            sidecar = root / "output/3loop_q41_integral_indices.meta.json"
            fp = self.diagrams["Q41"]["definition_sha256"]
            sidecar.write_text(json.dumps({"basis_fingerprint": fp}))
            row = inv.diagram_sources(root, "Q41", fp)
            self.assertEqual(row["coordinate_sidecar_status"], "NATIVE_OR_UNDECLARED_COORDINATES")
            self.assertIsNone(row["canonical_target_count_verified"])
            sidecar.write_text(json.dumps({"registered_definition_sha256": fp}))
            row = inv.diagram_sources(root, "Q41", fp)
            self.assertEqual(row["coordinate_sidecar_status"], "REGISTERED_FINGERPRINT_REPORTED")
            self.assertIsNone(row["new_reduction_target_count"])

    def test_nested_form_and_table_are_only_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = root / inv.Q01_RESULT
            result.mkdir(parents=True)
            for name in ("some.inc", "id2int", "kira", "masters"):
                (result / name).write_text("fixture")
            other = root / "output/kira_q01_4line/results/Q01_4line"
            other.mkdir(parents=True)
            (other / "x.inc").write_text("not Q01_full")
            rows = inv.discover_projects(root, self.families)
            self.assertEqual(len(rows["Q01_full"]), 1)
            self.assertTrue(rows["Q01_full"][0]["form_export_present"])
            self.assertTrue(rows["Q01_full"][0]["table_and_id2int_present"])
            self.assertEqual(rows["Q01_full"][0]["candidate_kind"], "FORM_EXPORT_PRESENT_UNVERIFIED")
            (result / "some.inc").unlink()
            (result / "id2int").unlink()
            self.assertEqual(inv.discover_projects(root, self.families)["Q01_full"][0]["candidate_kind"],
                             "NO_EXPLICIT_REDUCTION_EXPORT_FOUND")

    def fixture_q01(self, root):
        # Deliberately synthetic keys and coefficients. This tests structure,
        # not physical identities, rank, reduction validity, or exact values.
        defs = copy.deepcopy(self.defs)
        family = "Q01_full"
        master_strings = next(x["masters"] for x in self.catalogue["families"] if x["family"] == family)
        master_keys = [inv.parse_key(s, family) for s in master_strings]
        def key(i):
            return family + "[" + ",".join(map(str, (10000 + i,) + (0,) * 11)) + "]"
        project, result = root / inv.Q01_PROJECT, root / inv.Q01_RESULT
        result.mkdir(parents=True)
        native = root / "output/3loop_q01_integral_indices.txt"
        native.write_text("\n".join("I(" + ",".join(map(str, (i,) + (0,) * 11)) + ")" for i in range(910)))
        targets = master_strings[:33] + [key(i) for i in range(911)]
        mandatory = targets + master_strings[33:]
        (project / "q01_944_targets").write_text("\n".join(targets))
        (project / inv.Q01_TARGET).write_text("\n".join(mandatory))
        (result / "masters.final").write_text("\n".join(x + "   # 56" for x in master_strings))
        (result / "masters").write_text("\n".join(x + "   # 56" for x in master_strings))
        def form_key(k):
            return k.replace("[", "(").replace("]", ")")
        (result / f"kira_{inv.Q01_TARGET}.inc").write_text("\n".join(
            "id " + form_key(key(i)) + " = " + form_key(master_strings[0]) + "*(1);"
            for i in range(911)))
        cfg = result.parent.parent / "config"
        cfg.mkdir()
        (cfg / "integralfamilies.yaml").write_bytes(b"synthetic config")
        defs["families"][family]["source_config_sha256"] = inv.sha(b"synthetic config")
        (cfg / "kinematics.yaml").write_bytes(defs["kinematics_yaml"].encode())
        coeffs = {"pass": True, "projected_native_terms": 910, "bridge_unique_kira_targets": 944,
                  "exact944_targets": 944, "mandatory_boundary_targets": 971, "final60_forms": 60,
                  "nonzero_final60_coefficients": 60, "reduction_masters_final": 60,
                  "nonzero_extra_master_coefficients": [], "checks": {"example": True},
                  "basis_terms": [{"indices": list(k), "coefficient": "d+1", "nonzero": True}
                                  for k in master_keys]}
        cp = project / "q01_projected_amplitude_final60_coefficients.json"
        cp.write_text(json.dumps(coeffs))
        (project / "q01_master_coefficient_api_validation.json").write_text(json.dumps({
            "pass": True, "family": family, "native_terms": 910, "bridge_unique_targets": 944,
            "reduction_masters": 60, "nonzero_final_coefficients": 60, "extra_nonzero_masters": 0,
            "coefficient_mismatches": [], "checks": {"all_60_coefficients_match_reference_exactly": True}}))
        return defs, cp, coeffs

    def test_q01_historical_structure_match_never_claims_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            defs, path, _ = self.fixture_q01(root)
            before = path.read_bytes()
            out = inv.q01_inventory(root, self.catalogue, defs)
            self.assertEqual(out["status"], "HISTORICAL_STRUCTURE_MATCH_EXACT_REPLAY_PENDING")
            self.assertEqual((out["native_index_count"], out["canonical_target_count"],
                              out["boundary_target_count"], out["historical_coefficient_rows_matching_basis"]),
                             (910, 944, 971, 60))
            self.assertTrue(out["form_graph"]["closure"])
            self.assertEqual(out["form_graph"]["resolved_target_count"], 971)
            self.assertFalse(out["archive_registered"])
            self.assertFalse(out["exact_replay_performed"])
            self.assertEqual(path.read_bytes(), before)

    def test_q01_alt_dir_parent_config_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            defs, _, _ = self.fixture_q01(root)
            project = root / inv.Q01_PROJECT
            (project / "exact944_r9s3d1_firefly/config").rename(project / "config")
            job = project / "jobs_q01_exact944_r9s3d1_firefly_boundary.yaml"
            job.write_text(f"""jobs:
  - reduce_sectors:
      reduce:
        - {{topologies: [Q01_full], sectors: [511], r: 9, s: 3, d: 1}}
      select_integrals:
        select_mandatory_list:
          - [Q01_full,{inv.Q01_TARGET}]
      run_symmetries: true
      run_initiate: true
      run_triangular: false
      run_back_substitution: false
      run_firefly: true
      alt_dir: exact944_r9s3d1_firefly
  - kira2form:
      target:
        - [Q01_full,{inv.Q01_TARGET}]
      alt_dir: exact944_r9s3d1_firefly
""")
            out = inv.q01_inventory(root, self.catalogue, defs)
            self.assertEqual(out["config_origin"], "PARENT_PROJECT_VALIDATED_ALT_DIR_JOB")
            self.assertEqual(out["status"], "HISTORICAL_STRUCTURE_MATCH_EXACT_REPLAY_PENDING")
            job.write_text(job.read_text().replace("d: 1", "d: 2"))
            out = inv.q01_inventory(root, self.catalogue, defs)
            self.assertEqual(out["config_origin"], "ALT_DIR_BINDING_NOT_VERIFIED")
            self.assertIn("config", out["missing"])

    def test_q01_form_missing_and_cycle_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            defs, _, _ = self.fixture_q01(root)
            form = root / inv.Q01_RESULT / f"kira_{inv.Q01_TARGET}.inc"
            lines = form.read_text().splitlines()
            form.write_text("\n".join(lines[1:]))
            out = inv.q01_inventory(root, self.catalogue, defs)
            self.assertEqual(out["status"], "REVIEW_REQUIRED")
            self.assertEqual(out["form_graph"]["resolved_target_count"], 970)
            lhs = lines[0].split(" = ")[0].removeprefix("id ")
            form.write_text("\n".join([f"id {lhs} = {lhs};"] + lines[1:]))
            out = inv.q01_inventory(root, self.catalogue, defs)
            self.assertEqual(out["status"], "REVIEW_REQUIRED")
            self.assertTrue(any("cycle" in e for e in out["errors"]))

    def test_q01_duplicate_basis_and_false_pass_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            defs, path, coeffs = self.fixture_q01(root)
            coeffs["basis_terms"][1] = coeffs["basis_terms"][0]
            path.write_text(json.dumps(coeffs))
            out = inv.q01_inventory(root, self.catalogue, defs)
            self.assertEqual(out["status"], "REVIEW_REQUIRED")
            self.assertIsNone(out["historical_coefficient_rows_matching_basis"])
            coeffs["pass"] = False
            path.write_text(json.dumps(coeffs))
            self.assertEqual(inv.q01_inventory(root, self.catalogue, defs)["status"], "REVIEW_REQUIRED")

    def test_q01_incomplete_mandatory_scope_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            defs, _, _ = self.fixture_q01(root)
            p = root / inv.Q01_PROJECT / inv.Q01_TARGET
            lines = p.read_text().splitlines()
            lines[-1] = "Q01_full[99999,0,0,0,0,0,0,0,0,0,0,0]"
            p.write_text("\n".join(lines))
            out = inv.q01_inventory(root, self.catalogue, defs)
            self.assertEqual(out["status"], "REVIEW_REQUIRED")
            self.assertTrue(any("mandatory971 does not contain" in x for x in out["errors"]))


if __name__ == "__main__":
    unittest.main()
