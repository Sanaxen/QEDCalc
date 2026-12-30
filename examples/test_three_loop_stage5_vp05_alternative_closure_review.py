import copy
import unittest
from examples import three_loop_stage5_vp05_alternative_closure_review as a

class AlternativeReviewTests(unittest.TestCase):
    def trial(self):
        d=dict(guard=dict(success=True,reason="kira_exit",kira_returncode=0,mirror_failures=0),
               actual_count=63,exact_set_match=True,missing=[],extra=[],master_sha256=a.s.REFINED_MASTER_SHA,
               guard_sha256=a.WIDER_GUARD_SHA,log_sha256=a.WIDER_LOG_SHA)
        item={"l":2}
        r=dict(status=a.s.STATUS,state="COMPLETED",plan=item,detail=d,synthetic_master_list=False,
               full_closure_proven=False,promotion_ready=False,formal_s_retention=0)
        return r,item,d
    def test_match_and_reject_false_claim(self):
        r,item,d=self.trial()
        a.validate_match(r,item,d,a.WIDER_GUARD_SHA,a.WIDER_LOG_SHA)
        for field,value in (("full_closure_proven",True),("promotion_ready",True),("synthetic_master_list",True)):
            bad=copy.deepcopy(r);bad[field]=value
            with self.assertRaises(RuntimeError):a.validate_match(bad,item,d,a.WIDER_GUARD_SHA,a.WIDER_LOG_SHA)
    def test_reject_master_or_guard_mismatch(self):
        for field,value in (("missing",["x"]),("master_sha256","wrong"),("actual_count",64)):
            r,item,d=self.trial();d[field]=value
            with self.assertRaises(RuntimeError):a.validate_match(r,item,d,a.WIDER_GUARD_SHA,a.WIDER_LOG_SHA)
    def test_exact_inventory(self):
        from examples import three_loop_stage5_vp05_global_closure_preaudit as pa
        required={tuple([int(bool(sec&(1<<i))) for i in range(8)]+[-j,0,0,0])
                  for sec,n in pa.COUNTS.items() for j in range(n)}
        others={(1,0,0,0,0,0,0,0,-j,0,0,0) for j in range(452)}
        targets=required|others;masters=set(sorted(required)[:63]);links=required|set(sorted(others)[:18])
        k0=min(masters)
        pre=dict(status=pa.STATUS,mandatory_target_count=78,mandatory_covered=78,
                 union_target_count=530,union_covered=96,full_closure_proven=False,
                 targets=[dict(target=list(k),rule=[[list(k if k in masters else k0),"1"]] if k in links else None)
                          for k in sorted(targets)],union_unlinked=[list(k) for k in sorted(targets-links)])
        self.assertEqual(a.inventory(pre,masters,targets)["mandatory_s_exact"],78)
        bad=copy.deepcopy(pre);next(x for x in bad["targets"] if tuple(x["target"]) in required)["rule"]=None
        with self.assertRaises(RuntimeError):a.inventory(bad,masters,targets)

if __name__=="__main__":unittest.main()
