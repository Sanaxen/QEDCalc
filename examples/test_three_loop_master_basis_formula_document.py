import json
import re
import unittest

from examples import three_loop_master_basis_formula_document as doc
from three_loop import master_basis_correction_policy as policy
from three_loop.master_basis_api import PropagatorSpec


class FormulaDocumentTests(unittest.TestCase):
    def test_all_integral_identities_and_links(self):
        catalogue = policy.load_catalogue()
        text = doc.DOC.read_text(encoding="utf-8")
        doc.verify_roundtrip(text, catalogue)
        index = (doc.ROOT / "doc/THREE_LOOP_MASTER_BASIS_REGISTER.md").read_text(encoding="utf-8")
        anchors = re.findall(r"THREE_LOOP_MASTER_BASIS_FORMULAS.md#(\w+_final\d+)", index)
        self.assertEqual(len(anchors), 126)
        self.assertEqual(set(anchors), {r["basis_id"].lower() for r in catalogue.values()})

    def test_modified_integral_rejected(self):
        text = doc.DOC.read_text(encoding="utf-8")
        altered = text.replace(r"I_{\mathrm{Q01}}(0,0,0,1,1,1,0,0,0,0,0,0)",
                               r"I_{\mathrm{Q01}}(1,0,0,1,1,1,0,0,0,0,0,0)", 1)
        self.assertNotEqual(text, altered)
        with self.assertRaises(ValueError):
            doc.verify_roundtrip(altered, policy.load_catalogue())

    def test_source_scope_and_q01_order(self):
        source = json.loads(doc.SOURCES.read_text(encoding="utf-8"))["families"]
        self.assertEqual(set(source), set(policy.load_catalogue()))
        self.assertEqual(sum(bool(r["evidence_sha256"]) for r in source.values()),12)
        self.assertTrue(all(r["config_paths"] for r in source.values()))
        self.assertEqual(doc.formula(PropagatorSpec("k+l-p","m2")), "(k+l-p)^2-m^2")
        self.assertIn(r"P_{2}&=(k+l-p)^2-m^2", doc.DOC.read_text(encoding="utf-8"))
        self.assertEqual(source["Q01_full"]["evidence_sha256"],
                         "253433b318dd5c3ebe78d915cc489078803af7720969ef97d7e683199fd974c6")


if __name__ == "__main__":
    unittest.main()
