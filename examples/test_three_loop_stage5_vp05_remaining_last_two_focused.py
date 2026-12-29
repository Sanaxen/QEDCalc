"""Tests for the bounded final VP05 modular search; no host evidence required."""
import copy
import unittest
from examples import three_loop_stage5_vp05_remaining_last_two_focused as m


class LastTwoFocusedTests(unittest.TestCase):
    def receipt(self):
        master=(1,0,0,0,0,0,0,0,0,0,0,0)
        expected=(m.RES109,*m.CERT237_TARGETS)
        entries=[dict(target=k,path=f"proof{i}",sha256=str(i)*64) for i,k in enumerate(expected)]
        rows=[dict(target=k,exact_rule=[[master,"1"]],certificate_complete=True,
                   candidate_only=True,source_replay_verified=True,independent_exact_combination_verified=True,
                   samples=[True,True],sample_points=m.POINTS,candidate_relations=[],support=1,source_count=1)
              for k in expected]
        return dict(status=m.CERT237_STATUS,completed_residuals=1,completed_targets=3,
                    code_sha256=m.CERT237_CODE,conditional_on_pinned_substitutions=True,
                    production_inserted=False,full_closure_proven=False,promotion_ready=False,
                    residuals=rows[:1],results=rows[1:],proof_artifacts=entries,
                    evidence={x["path"]:x["sha256"] for x in entries}), {master}

    def test_receipt_rejects_incomplete_or_unpinned(self):
        data,masters=self.receipt()
        self.assertEqual(len(m.verify_237_receipt(data,masters)),4)
        for change in ("bad_flag","bad_pin","bad_point","bad_master"):
            bad=copy.deepcopy(data)
            if change=="bad_flag":bad["results"][0]["independent_exact_combination_verified"]=False
            if change=="bad_pin":bad["proof_artifacts"][0]["sha256"]="f"*64
            if change=="bad_point":bad["results"][0]["sample_points"]=((1000033,7,17),m.POINTS[1])
            if change=="bad_master":bad["results"][0]["exact_rule"]=[[m.RES109,"1"]]
            with self.subTest(change=change),self.assertRaises((RuntimeError,ValueError,AssertionError)):
                m.verify_237_receipt(bad,masters)

    def test_local_plan_deterministic_and_bounded(self):
        for top,focus in m.RESIDUALS.items():
            sec=m.sector(focus[0])
            self.assertTrue(all(m.descendant(k,top) and m.sector(k)!=top for k in focus))
            plan=m.seed_plan(sec,set(focus))
            self.assertEqual(set(plan[:len(focus)]),set(focus))
            self.assertEqual(plan,m.seed_plan(sec,set(reversed(focus))))
            self.assertEqual(len(plan),len(set(plan)))
            self.assertLessEqual(len(plan),m.MAX_NEW_SEEDS)
            self.assertTrue(all(m.valid_seed(k,sec) for k in plan))

    def test_generic_summary_and_protected_pivots(self):
        t=m.TARGETS[237][0];master=(1,0,0,0,0,0,0,0,0,0,0,0)
        e=m.Focus(m.POINTS[0],{master},{t})
        e.insert({t:1,master:-2%e.p},0)
        e.insert({master:1},1)
        self.assertNotIn(master,e.piv)
        self.assertEqual(e.relations,1)
        form,weights=e.form({t:1},True)
        self.assertEqual(form,{master:2})
        self.assertEqual(weights,{0:1})
        screens=m.summarize([[form],[{t:1}]],[t],{master})
        self.assertEqual([x["point"] for x in screens],list(m.POINTS))
        self.assertEqual([x["candidate_only"] for x in screens],[1,0])


if __name__=="__main__":unittest.main()
