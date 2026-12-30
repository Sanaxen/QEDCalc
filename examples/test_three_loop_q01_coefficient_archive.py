"""Synthetic archive tests; no solver or historical artifact mutation."""
import copy
import json
import unittest

import sympy as sp

from examples import three_loop_coefficient_inventory as inv
from examples import three_loop_q01_coefficient_archive as archive


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.families, _, cls.defs, cls.catalogue, _ = inv.load_scope(inv.ROOT)
        c = next(c for c in cls.catalogue["families"] if c["family"] == archive.FAMILY)
        cls.keys = [inv.parse_key(x, archive.FAMILY) for x in c["masters"]]

    def fixture(self):
        return {"projected_coefficient_symbols_after_D_to_d_normalization": ["d", "z"],
                "basis_terms": [
                    {"indices": list(k), "integral": archive.FAMILY + "[" + ",".join(map(str, k)) + "]",
                     "coefficient": f"({n}+d^2-z)/(d-1)", "symbols": ["d", "z"],
                     "nonzero": True, "final60": True, "coefficient_format": "fermat-maple"}
                    for n, k in enumerate(reversed(self.keys), 1)]}

    def test_exact_rational_parser(self):
        expr, n, d = archive.rational_expression("(d^2-1)/(d-1)", ["d"])
        self.assertEqual(expr, sp.Symbol("d") + 1)
        self.assertEqual((n, d), (expr, 1))
        self.assertEqual(archive.rational_expression("0", [])[0], 0)

    def test_parser_rejects_nonrational_or_executable_syntax(self):
        for text in ("0.5", "sqrt(d)", "x+1", "d**(1/2)", "d/0", "__import__('os')",
                     "d.__class__", "d^100000", "True"):
            with self.subTest(text=text), self.assertRaises((ValueError, SyntaxError)):
                archive.rational_expression(text, ["d"])

    def test_archive_rows_follow_registered_order_and_roundtrip(self):
        rows = archive.build_rows(self.fixture(), self.keys)
        self.assertEqual(len(rows), 60)
        self.assertEqual([tuple(r["indices"]) for r in rows], self.keys)
        self.assertEqual([r["master_number"] for r in rows], list(range(1, 61)))
        for row in rows:
            expr = archive.rational_expression(row["source_coefficient"], ["d", "z"])[0]
            pair = archive.rational_expression(
                f"({row['numerator']})/({row['denominator']})", row["symbols"])[0]
            self.assertEqual(expr, pair)

    def test_duplicate_missing_or_bad_index_rejected(self):
        for case in ("duplicate", "missing", "bad_key"):
            ref = self.fixture()
            rows = ref["basis_terms"]
            if case == "duplicate": rows[-1] = copy.deepcopy(rows[0])
            elif case == "missing": rows.pop()
            else: rows[0]["integral"] = "Q01_full[0]"
            with self.subTest(case=case), self.assertRaises(ValueError):
                archive.build_rows(ref, self.keys)

    def test_zero_coefficient_in_generic_rows_retained(self):
        ref = self.fixture()
        ref["basis_terms"][0].update(coefficient="d-d", nonzero=False)
        rows = archive.build_rows(ref, self.keys)
        self.assertEqual(sum(r["nonzero"] for r in rows), 59)
        self.assertEqual(sum(r["numerator"] == "0" for r in rows), 1)
        ref["basis_terms"][0]["nonzero"] = True
        with self.assertRaises(ValueError):
            archive.build_rows(ref, self.keys)

    def test_historical_path_binding(self):
        self.assertTrue(archive.path_ends(r"C:\Users\user\project\output\abc.json", "output/abc.json"))
        self.assertFalse(archive.path_ends("output/notabc.json", "output/abc.json"))

    def test_gate_rejects_unresolved_or_fresh_proof_claim(self):
        ref = {"status": "HISTORICAL_STRUCTURE_MATCH_EXACT_REPLAY_PENDING", "errors": [],
               "missing": [], "historical_coefficient_rows_matching_basis": 60,
               "archive_registered": False, "exact_replay_performed": False,
               "form_graph": copy.deepcopy(archive.EXPECTED)}
        report = {"catalogue_sha256": inv.CATALOGUE_SHA, "definitions_sha256": inv.DEFINITIONS_SHA,
                  "q01_reference": ref}
        self.assertIs(archive.check_recorded_closure(report), ref)
        for field, value in (("resolved_target_count", 970), ("exact_coefficients_replayed", True),
                             ("closure", False)):
            bad = copy.deepcopy(report)
            bad["q01_reference"]["form_graph"][field] = value
            with self.assertRaises(ValueError):
                archive.check_recorded_closure(bad)

    def test_historical_diagnostic_detected_not_interpreted(self):
        ref = self.fixture()
        ref["basis_terms"][0]["coefficient"] = (
            "*** Inappropriate symbol: ; matching ')' expected. "
            "*** Error occurred at this point: 214439153932d^26+q; >")
        ref["basis_terms"][1]["coefficient"] = "214439153932d^26+1"
        ref["basis_terms"][2]["coefficient"] = "1.2"
        rows = archive.audit_saved_rows(ref, self.keys)
        self.assertEqual(len(rows), 60)
        self.assertEqual(rows[-1]["status"], "FERMAT_DIAGNOSTIC_IN_COEFFICIENT")
        self.assertTrue(rows[-2]["implicit_numeric_product"])
        self.assertEqual(rows[-2]["status"], "NO_KNOWN_DIAGNOSTIC_LEXICAL_ONLY")
        self.assertEqual(rows[-3]["status"], "REVIEW_UNSUPPORTED_CHARACTERS")

    def test_historical_audit_requires_every_key(self):
        ref = self.fixture()
        ref["basis_terms"].pop()
        with self.assertRaises(ValueError):
            archive.audit_saved_rows(ref, self.keys)

    def test_formula_document_numbering_and_scope(self):
        rows = archive.build_rows(self.fixture(), self.keys)
        doc = archive.render_markdown({
            "basis_id": "Q01_final60", "definition_sha256": self.families[archive.FAMILY]["definition_sha256"],
            "definition": self.defs["families"][archive.FAMILY], "coefficients": rows,
            "provenance": {"inventory_receipt_sha256": archive.RECEIPT_SHA, "source_files": {}}})
        self.assertEqual(doc.count("### Master "), 60)
        self.assertIn("### Master 60", doc)
        self.assertIn("overall physical prefactor is not reconciled", doc)
        self.assertIn("no fresh exact re-synthesis", doc)


if __name__ == "__main__":
    unittest.main()
