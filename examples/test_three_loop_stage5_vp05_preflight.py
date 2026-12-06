import unittest
from examples.three_loop_stage5_vp05_preflight import summarize,EXPECTED
class GapTests(unittest.TestCase):
    def rows(self):
        return [{"seed":seed,"sector":sec,"local_evidence_present":sec not in missing,"full_seed_closure_proven":False} for seed,missing in EXPECTED.items() for sec in sorted(set(range(1,13))|set(EXPECTED["r8s6d2"]))]
    def test_counts(self):
        self.assertEqual(sum(x["local_evidence"] for x in summarize(self.rows()).values()),57)
    def test_duplicate(self):
        a=self.rows();a[0]=a[1]
        with self.assertRaises(ValueError):summarize(a)
    def test_no_global_claim(self):
        a=self.rows();a[0]["full_seed_closure_proven"]=True
        with self.assertRaises(ValueError):summarize(a)
