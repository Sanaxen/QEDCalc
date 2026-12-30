"""Stage 4 registration regression and optional local evidence verification."""
import unittest
from collections import Counter
from three_loop.canonical_family_registry import _master_basis_id

LEGACY = {
    "Q01_full": "Q01_final60",
    "Q02_full": "Q02_final17",
    "Q03_full": "Q03_final136",
    "Q04_full": "Q04_final92",
    "Q05_full": "Q05_final13",
    "Q06_full": "Q06_final91",
    "Q07_full": "Q07_final25",
    "Q08_full": "Q08_final12",
    "Q09_full": "Q09_final17",
    "Q10_full": "Q10_final13",
    "Q11_full": "Q11_final129",
    "Q12_full": "Q12_final24",
    "Q13_full": "Q13_final229",
    "Q14_full": "Q14_final202",
    "Q15_full": "Q15_final86",
    "Q16_full": "Q16_final203",
    "Q17_full": "Q17_final23",
    "Q18_full": "Q18_final3",
    "Q19_full": "Q19_final121",
    "Q20_full": "Q20_final1",
    "Q22_full": "Q22_final14",
    "Q24_full": "Q24_final271",
    "VP03_full": "VP03_final17",
    "VP04_full": "VP04_final15",
    "VP01_full": "VP01_final28",
    "VP02_full": "VP02_final30",
}
NEW = {
    "Q28_full": "Q28_final12",
    "VP07_full": "VP07_final32",
    "VP08_full": "VP08_final29",
    "VP4A_full": "VP4A_final10",
    "VP4B_full": "VP4B_final14",
    "VP4C_full": "VP4C_final10",
    "VP22_full": "VP22_final9",
    "LBL01_full": "LBL01_final124",
    "LBL03_full": "LBL03_final204",
    "LBL04_full": "LBL04_final204",
    "LBL05_full": "LBL05_final204",
    "LBL06_full": "LBL06_final124",
}
DEFERRED = {"VP05_full", "Q21_full", "Q23_full", "Q27_full",
            "Q29_full", "Q30_full", "LBL02_full"}

# Stage4 is a historical snapshot; current registry includes Stage5-A.
STAGE5A = {"Q21_full":"Q21_final43","Q27_full":"Q27_final121","Q29_full":"Q29_final133"}
STAGE5_Q23 = {"Q23_full": "Q23_final159"}
STAGE5_Q30 = {"Q30_full": "Q30_final63"}
STAGE5_LBL02 = {"LBL02_full": "LBL02_final204"}
STAGE5_VP05 = {"VP05_full":"VP05_final63"}
PRE_VP05_PENDING = DEFERRED - set(STAGE5A) - set(STAGE5_Q23) - set(STAGE5_Q30) - set(STAGE5_LBL02)
CURRENT_PENDING = PRE_VP05_PENDING - set(STAGE5_VP05)

from three_loop.master_basis_correction_policy import CORRECTED_IDS
HISTORICAL_REGISTERED = LEGACY | NEW | STAGE5A | STAGE5_Q23 | STAGE5_Q30 | STAGE5_LBL02 | STAGE5_VP05
CURRENT_REGISTERED = HISTORICAL_REGISTERED | CORRECTED_IDS

class RegistrationTests(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(len(LEGACY), 26)
        self.assertEqual(len(NEW), 12)
        self.assertEqual(sum(int(x.split("_final")[1]) for x in NEW.values()), 976)
        self.assertFalse(set(LEGACY) & set(NEW))
        for family, basis in CURRENT_REGISTERED.items():
            self.assertEqual(_master_basis_id(family), basis, family)
        for family in CURRENT_PENDING | {"unknown_full"}:
            self.assertIsNone(_master_basis_id(family), family)

    def test_schedule(self):
        from three_loop.integral_family_classification import load_topologies
        from three_loop.master_basis_schedule import build_master_basis_schedule
        rows = load_topologies()
        schedule = build_master_basis_schedule(rows)
        self.assertTrue(schedule["audit_pass"], schedule["errors"])
        self.assertEqual(schedule["canonical_family_count"], 45)
        self.assertEqual(schedule["master_basis_complete_family_count"], 45)
        self.assertEqual(schedule["master_basis_pending_family_count"], 0)
        self.assertEqual({r["canonical_family_id"]: r["master_basis_id"]
                          for r in schedule["completed"]}, CURRENT_REGISTERED)
        self.assertEqual({r["canonical_family_id"] for r in schedule["schedule"]}, CURRENT_PENDING)
        self.assertEqual(schedule["complete_diagram_coverage"] +
                         schedule["pending_diagram_coverage"], len(rows))
        self.assertEqual(len(rows), 72)
        self.assertEqual(schedule["open_mathematical_reviews"], [])
        from three_loop import vp03_operational_review_policy as vp03
        vp03_entry=next(r for r in schedule["completed"] if r["canonical_family_id"]==vp03.FAMILY)
        self.assertEqual(vp03_entry["master_basis_certification"],vp03.metadata())
        vp05=next(r for r in schedule["completed"] if r["canonical_family_id"]=="VP05_full")
        self.assertFalse(vp05["master_basis_certification"]["full_closure_proven"])

def verify_local():
    from examples import three_loop_stage4_promotion_review as review
    from examples import three_loop_master_basis_batch_controller as c
    with c._controller_lock():
        report = review.load(c.AUDIT_DIR / "three_loop_stage4_promotion_review.json")
        rows = report["families"]
        review.require(len(rows) == 45 and len({r["family"] for r in rows}) == 45,
                       "Invalid review family scope")
        review.require(report["status"] == "READ_ONLY_REVIEW_NOT_PROMOTION"
                       and report["schema_version"] == 1
                       and not report["unknown_deferred"], "Invalid review identity")
        counts = Counter(r["status"] for r in rows)
        review.require(counts == report["counts"], "Report counts mismatch")
        ready = {r["family"]: r for r in rows if r["status"] == "READY_EVIDENCE_MATCH"}
        review.require({k:r["basis_id"] for k,r in ready.items()} == NEW,
                       "Reviewed candidates mismatch")
        review.require(set(c._load_deferred()["active"]) in (DEFERRED, DEFERRED - set(STAGE5A), DEFERRED - set(STAGE5A) - set(STAGE5_Q23), DEFERRED - set(STAGE5A) - set(STAGE5_Q23) - set(STAGE5_Q30), PRE_VP05_PENDING, CURRENT_PENDING),
                       "Deferral ledger mismatch")
        c._cache_registry_once()
        for family, prior in ready.items():
            current = review.verify_ready(family, c._promotion_ready_path(family))
            for key in ("basis_id", "master_count", "proof_mode"):
                review.require(current[key] == prior[key], family + ": " + key)
            def evidence(row):
                return {str(review.scoped(e["path"], c.ROOT / "output")): e["sha256"]
                        for e in row["evidence"]}
            review.require(evidence(current) == evidence(prior),
                           family + ": evidence hashes changed")
            print("STAGE4_REGISTERED_EVIDENCE_MATCH", family, current["basis_id"], flush=True)
        print("STAGE4_HISTORICAL_REGISTRATION_VERIFIED 12 evidence matches; current registry tested separately", flush=True)

if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--verify-local"]:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(RegistrationTests)
        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
            raise SystemExit(1)
        verify_local()
    else:
        unittest.main()

