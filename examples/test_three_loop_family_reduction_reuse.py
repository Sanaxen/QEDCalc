"""Family union, exact overlap, gap-only job and two-diagram orchestration."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import sympy as sp
from examples import three_loop_direct_family_batch as batch
from examples import three_loop_family_reduction_reuse as f


class FamilyReuseTests(unittest.TestCase):
    def setUp(self):
        self.field=f.core.ExactField(("d","m","z"),((101,3,5,7),(103,7,11,13),(107,13,17,19)))
        self.master=(1,)*8+(0,)*4
        self.a=(2,)+self.master[1:]
        self.b=(3,)+self.master[1:]
        self.c=(4,)+self.master[1:]

    def test_union_and_gap_dependency(self):
        d=sp.Symbol("d")
        rules,zeros=f.normalize_rules({self.master},{self.a:((d,self.b),)},set(),self.field)
        gap=f.closure({self.master},rules,zeros,{self.a,self.c})
        self.assertEqual(gap["missing_dependencies"],[list(self.b),list(self.c)])
        rules,zeros=f.merge_graph(rules,zeros,{self.b:((1,self.master),)}, {self.c},self.field)
        self.assertTrue(f.closure({self.master},rules,zeros,{self.a,self.c})["closure"])
        rr,zz=f.reachable_graph({self.master},rules,zeros,{self.a})
        self.assertEqual(set(rr),{self.a,self.b});self.assertFalse(zz)
        with self.assertRaises(ValueError):f.merge_graph(rules,zeros,{self.b:((2,self.master),)},set(),self.field)
        with self.assertRaises(ValueError):f.merge_graph(rules,zeros,{self.c:((1,self.master),)},set(),self.field)
        with self.assertRaises(ValueError):f.closure({self.master},{self.a:((1,self.b),),self.b:((1,self.a),)},set(),{self.a})

    def test_gap_job_registered_scope(self):
        _,_,defs,cat,_=f.inv.load_scope(f.inv.ROOT)
        family="Q02_full";keys={f.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        missing={self.c};files,seed=f.gap_files(family,defs["families"][family],defs["kinematics_yaml"],keys,missing)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/f.TARGET;p.write_bytes(files[f.TARGET])
            self.assertEqual(f.inv.key_file(p,family),keys|missing)
        self.assertGreaterEqual(seed["r"],11)
        self.assertIn(b"select_mandatory_list",files["jobs.yaml"])
        self.assertIn(b"kira2form",files["jobs.yaml"])

    def test_q10_gap_job_registered_scope(self):
        _,_,defs,cat,_=f.inv.load_scope(f.inv.ROOT)
        family="Q10_full";definition=defs["families"][family]
        keys={f.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        missing={(1,2,2,1,1,1,1,0,0,0,0,0)}
        self.assertEqual(len(keys),13)
        files,seed=f.gap_files(family,definition,defs["kinematics_yaml"],keys,missing)
        self.assertEqual(seed,{"r":9,"s":4,"d":2})
        self.assertEqual(f.inv.sha(files["config/integralfamilies.yaml"]),definition["source_config_sha256"])
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/f.TARGET;p.write_bytes(files[f.TARGET])
            self.assertEqual(f.inv.key_file(p,family),keys|missing)
        self.assertIn(b"topologies: [Q10_full], sectors: [127]",files["jobs.yaml"])
        self.assertIn(b"select_mandatory_list",files["jobs.yaml"])
        self.assertIn(b"kira2form",files["jobs.yaml"])
        # A growing real demand expands the seed and does not change the basis.
        higher={(1,2,2,1,1,1,1,-5,0,0,0,0)}
        _,larger=f.gap_files(family,definition,defs["kinematics_yaml"],keys,higher)
        self.assertEqual(larger,{"r":9,"s":5,"d":2})

    def test_q07_gap_job_registered_scope(self):
        _,_,defs,cat,_=f.inv.load_scope(f.inv.ROOT)
        family="Q07_full";definition=defs["families"][family]
        keys={f.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        self.assertEqual(len(keys),30)
        missing={(1,1,2,1,1,1,1,1,-5,0,0,0)}
        files,seed=f.gap_files(family,definition,defs["kinematics_yaml"],keys,missing)
        self.assertEqual(seed,{"r":9,"s":5,"d":2})
        self.assertEqual(f.inv.sha(files["config/integralfamilies.yaml"]),definition["source_config_sha256"])
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/f.TARGET;p.write_bytes(files[f.TARGET])
            self.assertEqual(f.inv.key_file(p,family),keys|missing)
        self.assertIn(b"topologies: [Q07_full], sectors: [255]",files["jobs.yaml"])
        self.assertIn(b"run_firefly: true",files["jobs.yaml"])

    def test_q22_gap_job_registered_scope(self):
        _,_,defs,cat,_=f.inv.load_scope(f.inv.ROOT)
        family="Q22_full";definition=defs["families"][family]
        keys={f.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        self.assertEqual(len(keys),30)
        missing={(1,1,1,2,1,1,1,1,0,0,0,0)}
        files,seed=f.gap_files(family,definition,defs["kinematics_yaml"],keys,missing)
        self.assertEqual(seed,{"r":9,"s":3,"d":2})
        self.assertEqual(f.inv.sha(files["config/integralfamilies.yaml"]),definition["source_config_sha256"])
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/f.TARGET;p.write_bytes(files[f.TARGET])
            self.assertEqual(f.inv.key_file(p,family),keys|missing)
        self.assertIn(b"topologies: [Q22_full], sectors: [255]",files["jobs.yaml"])
        self.assertIn(b"run_firefly: true",files["jobs.yaml"])
        _,larger=f.gap_files(family,definition,defs["kinematics_yaml"],keys,{(1,1,1,2,1,1,1,1,-5,0,0,0)})
        self.assertEqual(larger,{"r":9,"s":5,"d":2})

    def test_six_family_gap_jobs_registered_scope_and_demand_expansion(self):
        _,_,defs,cat,_=f.inv.load_scope(f.inv.ROOT)
        cases={"Q05_full":(31,3),"Q09_full":(32,2),"Q18_full":(36,1),
               "Q20_full":(38,1),"Q17_full":(61,2),"Q12_full":(63,2)}
        for family,(count,d) in cases.items():
            with self.subTest(family=family):
                definition=defs["families"][family]
                keys={f.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
                self.assertEqual(len(keys),count)
                demand=tuple(batch.context(batch.ROOT,batch.FAMILY_GROUPS[family][0])[0]["seed"])
                files,seed=f.gap_files(family,definition,defs["kinematics_yaml"],keys,{demand})
                self.assertEqual(seed,{"r":9,"s":3,"d":d})
                self.assertEqual(f.inv.sha(files["config/integralfamilies.yaml"]),definition["source_config_sha256"])
                with TemporaryDirectory() as tmp:
                    p=Path(tmp)/f.TARGET;p.write_bytes(files[f.TARGET])
                    self.assertEqual(f.inv.key_file(p,family),keys|{demand})
                self.assertIn(("topologies: ["+family+"], sectors: [255]").encode(),files["jobs.yaml"])
                self.assertIn(b"run_firefly: true",files["jobs.yaml"])
                expanded=list(demand);expanded[0]+=5;expanded[8]=-6
                _,larger=f.gap_files(family,definition,defs["kinematics_yaml"],keys,{tuple(expanded)})
                self.assertEqual(larger,{"r":14,"s":6,"d":6})

    def test_q10_family_orchestration(self):
        sig={"symbols":["d","m","z"],"points":[[101,3,5,7],[103,7,11,13],[107,13,17,19]]}
        def prepared(g,k):return {"signature":sig,"fingerprint":g},{"rows":[{"indices":list(k)}]},None
        pair=batch.FAMILY_GROUPS["Q10_full"]
        self.assertEqual(pair,("Q10","Q50"))
        reuse={"coverage":{"closure":True},"individual_coverage":{g:{"closure":True} for g in pair},"source_files":{}}
        rules={self.a:((1,self.master),),self.b:((2,self.master),)}
        with patch.object(batch.batch,"registry",return_value={}),patch.object(batch,"prepare",side_effect=[prepared("Q10",self.a),prepared("Q50",self.b)]) as prep, \
             patch.object(f,"review_family",return_value=(reuse,(self.master,),rules,set())) as review, \
             patch.object(batch,"synthesize",return_value=0) as synthesis:
            self.assertEqual(batch.run_family(batch.ROOT,pair),0)
            self.assertEqual(prep.call_count,2);review.assert_called_once();self.assertEqual(synthesis.call_count,2)
            self.assertEqual(review.call_args.args[1:3],("Q10_full",{"Q10":{self.a},"Q50":{self.b}}))

    def test_q02_pair_mapping(self):
        for g,mapping in [("Q02",[1,2,3,4,5,4,6,7,8]),("Q45",[4,5,4,3,2,1,7,8,6])]:
            sig,definition,topo,atoms,raw,reg,rules,mapped=batch.context(batch.ROOT,g)
            self.assertEqual(sig["basis"]["basis_id"],"Q02_final31")
            self.assertEqual(sig["raw_to_registered"],mapping)
            self.assertEqual(sig["seed"],[1,1,1,2,1,1,1,1,0,0,0,0])
            self.assertTrue(all(sp.expand(x+reg[i-1])==0 for x,i in zip(mapped,mapping)))

    def test_family_runs_both_then_review_once(self):
        sig={"symbols":["d","m","z"],"points":[[101,3,5,7],[103,7,11,13],[107,13,17,19]]}
        p2=({"signature":sig,"fingerprint":"f2"},{"rows":[{"indices":list(self.a)}]},None)
        p45=({"signature":sig,"fingerprint":"f45"},{"rows":[{"indices":list(self.b)}]},None)
        reuse={"coverage":{"closure":False},"individual_coverage":{"Q02":{"closure":True},"Q45":{"closure":False,"unresolved_targets":[list(self.b)]}},
               "source_files":{}}
        with patch.object(batch.batch,"registry",return_value={}),patch.object(batch,"prepare",side_effect=[p2,p45]) as prep, \
             patch.object(f,"review_family",return_value=(reuse,(self.master,),{self.a:((1,self.master),)},set())) as review, \
             patch.object(batch,"synthesize",return_value=0) as synthesis:
            self.assertEqual(batch.run_family(batch.ROOT,("Q02","Q45")),2)
            self.assertEqual(prep.call_count,2);review.assert_called_once();synthesis.assert_called_once()
            self.assertEqual(review.call_args.args[2],{"Q02":{self.a},"Q45":{self.b}})


if __name__=="__main__":
    unittest.main()
