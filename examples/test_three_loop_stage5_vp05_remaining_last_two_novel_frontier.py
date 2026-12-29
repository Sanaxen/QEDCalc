"""Tests for the novel-only frontier and prior receipt gates."""
import copy
import unittest
from examples import three_loop_stage5_vp05_remaining_last_two_novel_frontier as m


class FrontierTests(unittest.TestCase):
    def test_focus_and_novel_budget(self):
        for top,wanted in ((237,229),(238,238)):
            sec,focus=m.frontier_scope(top)
            self.assertEqual(sec,wanted)
            ds=((0,0),(0,1))
            full=m.novel_plan(sec,focus,set(),ds,40)
            seen={(k,ij) for k in full for ij in ds}
            next_plan=m.novel_plan(sec,focus,seen,ds,40)
            self.assertEqual(len(next_plan),40)
            self.assertFalse(set(full)&set(next_plan))
            self.assertEqual(next_plan,m.novel_plan(sec,focus,seen,ds,40))
            self.assertTrue(all(m.frontier_valid(k,sec) for k in next_plan))
            self.assertEqual(m.novel_plan(sec,focus,seen,ds,0),[])
            # Even a partially seen seed remains eligible.
            self.assertEqual(set(m.novel_plan(sec,focus,{(k,ds[0]) for k in focus},ds,len(focus))),focus)

    def make_receipt(self,sec):
        t=m.TARGETS[sec][0]; a,b=m.RESIDUALS[sec]
        master=(1,0,0,0,0,0,0,0,0,0,0,0)
        rec=dict(status=m.PREVIOUS_STATUS,sector=sec,code_sha256=m.PREVIOUS_CODE,
            clean_generic_screen=False,both_candidate_only=0,candidate_relations=[0,0],
            singular_source_indices=[[],[]],candidate_relation_examples=[],production_inserted=False,
            full_closure_proven=False,promotion_ready=False,targets=[t],baseline_residuals=[a,b],
            screens=[dict(point=pt) for pt in m.POINTS],witnesses=[],generated_stages=[],evidence={})
        for n,pt in enumerate(m.POINTS):
            w=rec["witnesses"]
            if sec==237:
                w.append(dict(point=n,target=t,candidate_only=False,weights=[[0,1]],remainder=[[master,1],[a,2],[b,pt[0]-2]]))
                w.extend(dict(point=n,target=k,candidate_only=False,weights=[],remainder=[[k,1]]) for k in (a,b))
            else:
                w.append(dict(point=n,target=t,candidate_only=False,weights=[],remainder=[[t,1]]))
                w.extend(dict(point=n,target=k,candidate_only=True,weights=[[0,1]],remainder=[[master,1]]) for k in (a,b))
        return rec,{master}

    def test_receipt_gates(self):
        for sec in (237,238):
            r,masters=self.make_receipt(sec)
            self.assertEqual(m.validate_prior(r,sec,masters),[])
            bad=copy.deepcopy(r);bad["witnesses"][0]["candidate_only"]=True
            with self.assertRaises((RuntimeError,ValueError,AssertionError)):
                m.validate_prior(bad,sec,masters)
            bad=copy.deepcopy(r);bad["candidate_relations"]=[0,1]
            with self.assertRaises((RuntimeError,ValueError,AssertionError)):
                m.validate_prior(bad,sec,masters)
        r,masters=self.make_receipt(237)
        r["witnesses"][0]["remainder"][2][1]=1
        with self.assertRaises((RuntimeError,ValueError,AssertionError)):
            m.validate_prior(r,237,masters)

    def test_difference_not_individual_proof(self):
        a,b=m.RESIDUALS[237];master=(1,0,0,0,0,0,0,0,0,0,0,0)
        e=m.Focus(m.POINTS[0],{master},{a,b})
        e.insert({a:1,b:e.p-1,master:e.p-3},0)
        difference,weights=e.form({a:1,b:e.p-1},True)
        self.assertEqual(difference,{master:3})
        self.assertEqual(weights,{0:1})
        self.assertTrue(any(set(e.form({k:1})[0])-{master} for k in (a,b)))


if __name__=="__main__":unittest.main()
