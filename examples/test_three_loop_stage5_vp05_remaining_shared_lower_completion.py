import copy
import unittest
from examples import three_loop_stage5_vp05_remaining_shared_lower_completion as m

def receipt(sec):
    clean=sec==237
    k=tuple(int(bool(204&1<<i)) for i in range(12))
    ref=dict(index=0,kind="raw_ibp",source_path="raw",source_sha256="hash")
    return dict(status=m.prev.STATUS,top=sec,code_sha256=m.LEAF_CODE,analytic_code_sha256=m.ANALYTIC_CODE,
        prior_joint_sha256=m.JOINT_REPORTS[sec][1],prior_joint_replay_verified=True,analytic_regression_rows=105,
        conditional_prior_upper_form=clean,clean_generic_screen=clean,candidate_relations=[0,0],
        production_inserted=False,full_closure_proven=False,promotion_ready=False,
        generated_stages=[dict(path="raw",sha256="hash",seed_count=329 if clean else 27)],new_seed_count=329 if clean else 27,
        evidence={"raw":"hash"},sources=[ref],source_count=1,witnesses=[
            dict(point=pt,weights=[[0,1]],remainder=[[k,1]],original_target_remainder=[[k,1]],
                 localized_source_replay_verified=True,candidate_only=clean) for pt in m.POINTS])

class SharedLowerTests(unittest.TestCase):
    def test_receipt_gate(self):
        for sec in (237,238):self.assertEqual(set(m.validate_leaf(receipt(sec),sec)),{0})
    def test_reject_invalid_receipts(self):
        for field,value in (("candidate_relations",[1,0]),("full_closure_proven",True),
                ("prior_joint_replay_verified",False),("new_seed_count",1),("evidence",{}),
                ("clean_generic_screen",True),("code_sha256","bad")):
            r=receipt(238);r[field]=value
            with self.assertRaises(RuntimeError):m.validate_leaf(r,238)
    def test_reject_invalid_weights(self):
        r=receipt(238);r["witnesses"][0]["weights"]=[[0,1],[0,2]]
        with self.assertRaises(RuntimeError):m.validate_leaf(r,238)
    def test_candidate_relation_guard(self):
        k=tuple(int(bool(204&1<<i)) for i in range(12))
        e=m.Coupled(m.POINTS[0],{k},set())
        e.insert({k:1},0)
        self.assertEqual(e.relations,1)

if __name__=="__main__":unittest.main()
