import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from examples.three_loop_stage5_registry_master_inventory import inspect_family, stable_references
from examples.three_loop_stage5_legacy_evidence_review import Evidence

F="Q03_full"
B="Q03_final2"
A=F+"[1,0,0,0,0,0,0,0,0,0,0,0]"
C=F+"[0,1,0,0,0,0,0,0,0,0,0,0]"
D=F+"[1,1,0,0,0,0,0,0,0,0,0,0]"
class InventoryTests(unittest.TestCase):
    def setup_case(self, root, raw, final, extra_source=False, mandatory=True):
        e=Evidence(root);e.audit.mkdir(parents=True)
        proj=e.output/"kira_q03";result=proj/"results"/F;result.mkdir(parents=True)
        src=e.audit/"source.txt";src.write_text(A+"\n"+C+"\n")
        for name,values in (("masters",raw),("masters.final",final)):
            if values is not None:(result/name).write_text("\n".join(values))
        if mandatory:(proj/"mandatory.txt").write_text("\n".join([A,C,D]))
        a={"family":F,"audit_pass":True,"stable_under_one_axis_extensions":True,
           "candidate_master_count":2,"candidate_master_file":str(src),
           "boundary_rows":[{"stable":True,"project":str(proj)}]}
        p=e.audit/"audit.json";p.write_text(json.dumps(a));paths=[p]
        if extra_source:
            other=e.audit/"other.txt";other.write_text(A+"\n"+D)
            q=e.audit/"other_audit.json";q.write_text(json.dumps({**a,"candidate_master_file":str(other)}));paths.append(q)
        return inspect_family(e,F,B,paths)
    def test_omission(self):
        with TemporaryDirectory() as t:
            r=self.setup_case(Path(t),[A,C,D],[A,C])
            self.assertEqual(r["status"],"RAW_SET_REVIEW_REQUIRED")
            self.assertEqual(r["bound_results"][0]["raw_outside_registered_and_mandatory"],[D])
    def test_final_subset_not_a_defect(self):
        with TemporaryDirectory() as t:
            r=self.setup_case(Path(t),[A,C],[A])
            self.assertEqual(r["status"],"BOUND_RAW_INVENTORY_NO_EXTRA")
    def test_final_only(self):
        with TemporaryDirectory() as t:
            self.assertEqual(self.setup_case(Path(t),None,[A,C])["status"],"RAW_LIST_NOT_AVAILABLE")
    def test_raw_missing(self):
        with TemporaryDirectory() as t:
            self.assertEqual(self.setup_case(Path(t),[A],[A])["status"],"RAW_SET_REVIEW_REQUIRED")
    def test_source_conflict(self):
        with TemporaryDirectory() as t:
            self.assertEqual(self.setup_case(Path(t),[A,C],[A,C],True)["status"],"SOURCE_MISSING_OR_CONFLICT")
    def test_no_matching_audit(self):
        with TemporaryDirectory() as t:
            self.assertEqual(inspect_family(Evidence(Path(t)),F,B,[])["status"],"SOURCE_MISSING_OR_CONFLICT")
    def test_unrelated_or_unstable(self):
        a={"family":F,"audit_pass":True,"stable_under_one_axis_extensions":True,
           "candidate_master_count":3,"baseline_master_count":2}
        self.assertFalse(stable_references(a,F,B,2))
        self.assertFalse(stable_references({**a,"candidate_master_count":2,"errors":["bad"]},F,B,2))
if __name__=="__main__":unittest.main()
