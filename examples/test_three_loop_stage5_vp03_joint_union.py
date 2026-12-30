"""Unit coverage for fixed target and guarded job logic."""
import unittest
from examples.three_loop_stage5_vp03_joint_union import validate_inventory
from examples.three_loop_stage5_vp03_inventory import classify

def fake():
    # Generate a complete independent fixture by enumerating nondotted
    # physical sectors, all with s=0.
    base={"VP03_full["+",".join(map(str,[(sec>>i)&1 for i in range(7)]+[0]*5))+"]"
          for sec in range(1,18)}
    extra=set()
    for j in range(20):
        p=[1,0,1,2,0,0,0,0,0,0,0,0]
        p[1]=j%2
        p[4]=(j//2)%2
        p[5]=(j//4)%2
        p[6]=(j//8)%2
        p[7+(j%5)]=-(1 if j<14 else 2 if j<19 else 3)
        extra.add("VP03_full["+",".join(map(str,p))+"]")
    named={"r8s3d0":base,"r7s4d0":base|extra,"r7s3d1":base}
    rows,detail,groups=classify(base,named,12,127)
    projects=[dict(seed=s,raw_master_match=True,raw_master_count=len(v),
        raw_only=[],copy_only=[],jobs_matches_current_recursive_render=True,
        family_config_matches_current_render=True,kinematics_matches_current_render=True,
        issues=["missing: standard_guard_exit.json"],logs=[{"completion_marker_only":True}]*2)
        for s,v in {"r7s3d0":base,**named}.items()]
    return dict(status="VP03_INVENTORY_NOT_REDUCTION_PROOF",family="VP03_full",
        registered_basis="VP03_final17",boundary_solver="masters",top_sector=127,index_count=12,
        actual_reduction_proven=False,global_independence_proven=False,registry_mutated=False,
        solver_executed=False,baseline=sorted(base),union=sorted(base|extra),boundaries=rows,
        extra_integrals=detail,extra_groups=groups,later_review={"matches_historical":True},
        union_evidence={"matches_union":True},historical_evidence=[{}]*6,projects=projects)

class JointTests(unittest.TestCase):
    def test_plan(self):
        plan=validate_inventory(fake())
        self.assertEqual((plan["seed"],len(plan["mandatory"]),len(plan["preferred"])),("r8s4d1",37,17))
        self.assertEqual(sum(plan["extra_sector_counts"].values()),20)
    def test_reject_stale_master(self):
        d=fake();d["projects"][2]["raw_master_match"]=False
        with self.assertRaises(ValueError):validate_inventory(d)
    def test_reject_missing_target(self):
        d=fake();d["union"].pop()
        with self.assertRaises(ValueError):validate_inventory(d)
    def test_reject_proof_flag(self):
        d=fake();d["actual_reduction_proven"]=True
        with self.assertRaises(ValueError):validate_inventory(d)
