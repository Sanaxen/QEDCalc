import io
import json
import itertools
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from examples import three_loop_stage5_vp05_s_truncated_union as m

class TruncatedUnionTests(unittest.TestCase):
    def test_source_envelope(self):
        rows=[{"index":7,"reference":{"kind":"raw_ibp","seed":[4]+[0]*11,"derivative":[2,4]}},
              {"index":9,"reference":{"kind":"ibp","seed":[1,-6]+[0]*10,"derivative":[0,0]}},
              {"index":11,"reference":{"kind":"prior_symmetry"}}]
        f=io.BytesIO(json.dumps({"sources":rows,"weights":["x"]}).encode())
        result=m.inventory(m.source_list(f))
        self.assertEqual((result["selected"],result["raw"],result["outside_r8s6d2"],result["max_rsd"]),(3,2,1,[4,6,3]))
        with self.assertRaises(RuntimeError):m.inventory(rows+[rows[0]])

    def test_target_protection_and_yaml(self):
        targets={tuple([1]+list(v)+[0]*7) for v in itertools.product(range(-3,3),repeat=4)
                 if sum(max(0,-x) for x in v)<=6 and sum(max(0,x-1) for x in v)<=2}
        targets=set(sorted(targets)[:529])
        # High-s explicit override in a one-line sector.
        targets.add((1,-6)+(0,)*10)
        self.assertEqual(len(targets),530)
        masters=set(sorted(targets)[:63])
        p=m.plan(targets,masters)
        self.assertEqual(p["explicit_s_caps"]["1"],6)
        self.assertEqual(p["explicit_s_caps"]["255"],6)
        self.assertEqual(p["untruncated_seed_estimate"],10370528)
        self.assertLess(p["truncated_seed_estimate"],p["untruncated_seed_estimate"])
        y=m.render_jobs(p)
        self.assertIn("      truncate_sp:\n        - {topologies: [VP05_full], l: 4}",y)
        self.assertIn("sectors: [1], r: 8, s: 6, d: 2",y)
        self.assertIn("run_triangular: false",y)
        bad=set(targets);bad.remove(next(iter(targets-masters)));bad.add((4,)+(0,)*11)
        with self.assertRaises(RuntimeError):m.plan(bad,masters)

    def test_wider_plan(self):
        targets={tuple([1]+list(v)+[0]*7) for v in itertools.product(range(-3,3),repeat=4)
                 if sum(max(0,-x) for x in v)<=6 and sum(max(0,x-1) for x in v)<=2}
        targets=set(sorted(targets)[:530]);masters=set(sorted(targets)[:63])
        item=m.plan(targets,masters,{218:5})
        wider,increased=m.wider_plan(item,targets,masters)
        self.assertEqual(wider["l"],2)
        self.assertEqual(wider["explicit_s_caps"],item["explicit_s_caps"])
        self.assertEqual(wider["mandatory"],item["mandatory"])
        self.assertEqual(wider["preferred"],item["preferred"])
        self.assertGreater(wider["truncated_seed_estimate"],item["truncated_seed_estimate"])
        self.assertTrue(increased)
        self.assertIn("l: 2",m.render_jobs(wider))
        with self.assertRaises(RuntimeError):m.wider_plan(wider,targets,masters)

    def test_refinement_caps(self):
        item={"l":4,"explicit_s_caps":{"90":3,"116":5,"255":6}}
        def seed(sec,s):
            a=[int(bool(sec&(1<<i))) for i in range(8)]+[-s,0,0,0]
            return tuple(a)
        extras={seed(90,3),seed(90,2),seed(116,3),seed(218,4),seed(255,6)}
        self.assertEqual(m.refinement_caps(item,extras),{90:4,116:6,218:5,255:6})
        with self.assertRaises(RuntimeError):m.refinement_caps(item,{seed(90,7)})
        with self.assertRaises(RuntimeError):m.verified_refinement(item,{"actual_count":971})

    def test_refuse_unreceipted_state(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"new";self.assertEqual(m.state(p,{},None),("NEW",None))
            p.mkdir()
            with self.assertRaises(FileNotFoundError):m.state(p,{},None)

if __name__=="__main__":unittest.main()
