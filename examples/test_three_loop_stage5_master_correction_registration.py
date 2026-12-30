import copy
import csv
import io
import unittest
from three_loop import master_basis_correction_policy as p
from three_loop.canonical_family_registry import _master_basis_id,_basis_review
from examples.three_loop_stage5_master_correction_registration import csv_text,verify_index
from three_loop.master_basis_api import load_registered_master_basis

class CorrectionRegistrationTests(unittest.TestCase):
    def test_catalogue_and_ids(self):
        cat=p.load_catalogue()
        self.assertEqual(len(cat),45)
        self.assertEqual(sum(r["master_count"] for r in cat.values()),3849)
        for f,r in cat.items():
            self.assertEqual(_master_basis_id(f),r["basis_id"])
            self.assertEqual(tuple(r["masters"]),load_registered_master_basis(f))
        self.assertEqual(sum(x["new_count"]-x["old_count"] for x in p.CORRECTIONS.values()),215)
        for f in p.CORRECTIONS:self.assertEqual(_basis_review(f)["master_basis_certification"],p.metadata(f))
    def test_csv(self):
        c=p.load_catalogue()
        verify_index(p.ROOT/"doc/THREE_LOOP_MASTER_BASIS_REGISTER.csv",c)
        rows=list(csv.DictReader(io.StringIO(csv_text(c))))
        self.assertEqual(len(rows),3849)
        self.assertEqual(len({x["integral"] for x in rows}),3849)
    def test_modified_catalogue(self):
        from three_loop.vp05_registration_policy import read
        a=read(p.ROOT/p.CATALOG_REL);a["families"][0]["masters"][0]="bad"
        with self.assertRaises(ValueError):p.validate_catalogue(a)
    def test_diagram_duplicate(self):
        from three_loop.vp05_registration_policy import read
        a=read(p.ROOT/p.CATALOG_REL);a["families"][1]["diagram_ids"]=a["families"][0]["diagram_ids"]
        with self.assertRaises(ValueError):p.validate_catalogue(a)
if __name__=="__main__":unittest.main()
