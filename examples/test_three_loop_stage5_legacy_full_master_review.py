import unittest
from examples.three_loop_stage5_legacy_full_master_review import candidate_sets,compare_exports,verify_q05_composition

class FullMasterReviewTests(unittest.TestCase):
    def example(self):
        base=[str(i) for i in range(17)]
        extra=[str(i) for i in range(17,31)]
        row={"family":"Q02_full","basis_id":"Q02_final17","baseline_masters":base,
            "status":"REVIEW_REQUIRED","axes":[{"config_matches_baseline":True,"exact_set_match":True,
                "master_file_inventory":{"masters.final":{"exact_set_match":True},
                "masters":{"count":31,"missing":[],"extra":list(extra),"noncanonical_selected":list(extra)}}} for _ in range(3)]}
        return row
    def test_full_sets(self):
        row=self.example()
        old,new=candidate_sets(row,"Q02")
        self.assertEqual((len(old),len(new)),(17,31))
    def test_equal_counts_not_equal_sets(self):
        row=self.example()
        inv=row["axes"][1]["master_file_inventory"]["masters"]
        inv["extra"][-1]="different";inv["noncanonical_selected"][-1]="different"
        with self.assertRaises(ValueError):candidate_sets(row,"Q02")
    def test_exact_coefficient_crosscheck(self):
        a={"rules":{"t":{"terms":{"m":"(d*d-1)/(d-1)"}}}}
        b={"rules":{"t":{"terms":{"m":"d+1"}}}}
        self.assertEqual(compare_exports(a,b),["t"])
        b["rules"]["t"]["terms"]["m"]="d+2"
        with self.assertRaises(ValueError):compare_exports(a,b)

    def test_q05_composition(self):
        old={"rules":{"t":{"terms":{"a":"d","m":"1"}}}}
        new={"rules":{"a":{"terms":{"b":"2"}},"b":{"terms":{"m":"1/(d-1)"}},
                      "t":{"terms":{"m":"(3*d-1)/(d-1)"}}}}
        self.assertEqual(verify_q05_composition(old,new,{"m"}),["t"])
        new["rules"]["t"]["terms"]["m"]="2"
        with self.assertRaises(ValueError):
            verify_q05_composition(old,new,{"m"})
    def test_q05_composition_reject_cycle(self):
        old={"rules":{"t":{"terms":{"a":"1"}}}}
        new={"rules":{"a":{"terms":{"b":"1"}},"b":{"terms":{"a":"1"}},
                      "t":{"terms":{"m":"1"}}}}
        with self.assertRaises(ValueError):
            verify_q05_composition(old,new,{"m"})
