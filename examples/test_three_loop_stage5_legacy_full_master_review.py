import unittest
from examples.three_loop_stage5_legacy_full_master_review import candidate_sets,compare_exports,verify_q05_composition,composite_q05,q07_firefly_plan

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

    def test_composite_ignores_unused_alternate(self):
        old={"rules":{"t":{"terms":{"a":"d","m":"1"}},"u":{"terms":{"m":"2"}}},
             "unresolved":["a"],"cycles":[],"missing_requested_rules":[]}
        new={"rules":{"a":{"terms":{"m":"1/d"}},"t":{"terms":{"x":"1"}},
                      "u":{"terms":{"m":"2"}}},"unresolved":["x"],"cycles":[],"missing_requested_rules":[]}
        r=composite_q05(old,new,{"m"})
        self.assertEqual(r["rules"]["t"],{"m":"2"})
        self.assertEqual(r["direct_cross_matches"],["u"])
        self.assertEqual(r["unused_alternate_rules"],["t"])
        new["rules"]["u"]["terms"]["m"]="3"
        with self.assertRaises(ValueError):composite_q05(old,new,{"m"})
        new["rules"]["a"]["terms"]={"x":"1"}
        with self.assertRaises(ValueError):composite_q05(old,new,{"m"})

    def test_q07_firefly_plan_preserves_target_scope(self):
        from types import SimpleNamespace
        from examples.three_loop_stage5_legacy_residual_union import jobs
        base=["m"+str(i) for i in range(30)]
        target=["t"+str(i) for i in range(41)]
        front=["x"+str(i) for i in range(1102)]
        p={"family":"Q07_full","preferred":base,"residual":target,"mandatory":base+target,
           "solver":"ordinary","seed":"r8s4d2","reduce_sectors":[255]}
        rules={k:{"terms":{base[0]:"1"}} for k in target}
        for k in target[10:]:rules[k]["terms"]={front[0]:"1"}
        rules[target[-1]]["terms"]={k:"1" for k in front}
        old={"family":"Q07_full","status":"FULL_MASTER_CANDIDATE_REVIEW_REQUIRED","plan":p,
             "registry_mutated":False,"actual_reduction_proven":False,
             "detail":{"guard":{"success":True},"exact_set_match":True,"log_reported_noncanonical":[],
                       "audit":{"cycles":[],"missing_requested_rules":[],"rules":rules,"unresolved":front}}}
        q=q07_firefly_plan(p,old)
        self.assertEqual(q["mandatory"],p["mandatory"])
        self.assertEqual(q["seed"],p["seed"])
        spec=SimpleNamespace(family_id="Q07_full",top_sector=255)
        self.assertIn("run_firefly: true",jobs(spec,q))
        self.assertIn("kira2form",jobs(spec,q))
        self.assertIn("run_firefly: false",jobs(spec,p))
        rules[target[0]]["terms"]={front[0]:"1"}
        with self.assertRaises(ValueError):q07_firefly_plan(p,old)
