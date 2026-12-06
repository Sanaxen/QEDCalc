import unittest
from examples.three_loop_stage5_vp05_preflight import summarize,EXPECTED,candidate_scope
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

class CandidateScopeTests(unittest.TestCase):
    def test_order(self):
        a=list(range(63))
        self.assertFalse(candidate_scope(a,list(reversed(a)),a)["same_order"])
    def test_membership(self):
        a=list(range(63))
        with self.assertRaises(ValueError):candidate_scope(a,a[:-1]+[99],a)
    def test_extra_target(self):
        a=list(range(63))
        with self.assertRaises(ValueError):candidate_scope(a,a,a+[99])
    def test_duplicate(self):
        a=list(range(63))
        with self.assertRaises(ValueError):candidate_scope(a,a,a+[1])

class ExchangeTests(unittest.TestCase):
    def test_pinned_difference(self):
        a=list(range(63));b=list(range(61))+[90,91]
        exchange={"legacy_count":63,"manifest_count":63,"common_count":61,"legacy_only":[61,62],"manifest_only":[90,91]}
        self.assertEqual(candidate_scope(a,b,b,exchange)["basis_exchange"],"PINNED_HISTORICAL_REPLAY_NOT_GLOBAL_CLOSURE")
    def test_different_exchange(self):
        a=list(range(63));b=list(range(61))+[90,91]
        exchange={"legacy_count":63,"manifest_count":63,"common_count":61,"legacy_only":[61,62],"manifest_only":[90,92]}
        with self.assertRaises(ValueError):candidate_scope(a,b,b,exchange)
