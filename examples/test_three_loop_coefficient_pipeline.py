"""Unified routing and safe skips; no gamma trace or Kira launched by tests."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples import three_loop_coefficient_pipeline as p


def row(g,f,status,route="direct"):
    return {"diagram":g,"family":f,"status":status,"route":route,"slots":13}


class PipelineTests(unittest.TestCase):
    def test_actual_scope_and_read_only_plan(self):
        with patch.object(p,"launch",side_effect=AssertionError("plan launched job")):
            rows=p.plan(p.ROOT)
            self.assertEqual(len(rows),72)
            self.assertEqual(sum(r["slots"] for r in rows),5999)
            entries=p.legacy.registry(p.ROOT)
            self.assertEqual({r["diagram"] for r in rows if r["status"]==p.DONE},set(entries))
            self.assertEqual(p.main(p.ROOT,p.parser().parse_args(["--plan-only","--family","Q10_full"])),0)

    def test_q07_family_common_dispatch(self):
        # Use actual catalogue and profile, independent of host checkpoints.
        with patch.object(p,"inspect_direct",return_value=({"status":"READY_TO_PREPARE"},None)), \
             patch.dict(p.gap.APPROVED,{},clear=True):
            rows=p.plan(p.ROOT,family="Q07_full")
        self.assertEqual([r["diagram"] for r in rows],["Q07","Q47"])
        self.assertEqual(sum(r["slots"] for r in rows),60)
        if any(r["status"]==p.DONE for r in rows):return
        self.assertTrue(all(r["route"]=="direct" for r in rows))
        with patch.object(p,"launch",return_value=2) as launch:
            self.assertEqual(p.execute(p.ROOT,rows),2)
            launch.assert_called_once_with(p.ROOT,"three_loop_direct_family_batch",["--family","Q07_full"],guarded=True,hours=None)

    def test_q22_family_common_dispatch(self):
        # Use actual catalogue and profile, independent of host checkpoints.
        with patch.object(p,"inspect_direct",return_value=({"status":"READY_TO_PREPARE"},None)), \
             patch.dict(p.gap.APPROVED,{},clear=True):
            rows=p.plan(p.ROOT,family="Q22_full")
        self.assertEqual([r["diagram"] for r in rows],["Q22","Q25"])
        self.assertEqual(sum(r["slots"] for r in rows),60)
        if any(r["status"]==p.DONE for r in rows):return
        self.assertTrue(all(r["route"]=="direct" for r in rows))
        with patch.object(p,"launch",return_value=2) as launch:
            self.assertEqual(p.execute(p.ROOT,rows),2)
            launch.assert_called_once_with(p.ROOT,"three_loop_direct_family_batch",["--family","Q22_full"],guarded=True,hours=None)

    def test_six_new_families_dispatch_once_each_and_continue_after_gap(self):
        expected={"Q05_full":("Q05","Q42",62),"Q09_full":("Q09","Q49",64),
                  "Q18_full":("Q18","Q38",72),"Q20_full":("Q20","Q40",76),
                  "Q17_full":("Q17","Q37",122),"Q12_full":("Q12","Q35",126)}
        diagrams={g for a,b,_ in expected.values() for g in (a,b)}
        # Force only these diagrams unregistered so the test remains meaningful
        # after their actual promotion. No host trace or solver is launched.
        registered=p.legacy.registry(p.ROOT)
        with patch.object(p.legacy,"registry",return_value={k:v for k,v in registered.items() if k not in diagrams}), \
             patch.object(p,"inspect_direct",return_value=({"status":"READY_TO_PREPARE"},None)), \
             patch.dict(p.gap.APPROVED,{},clear=True),patch.object(p,"pending_review",return_value=None):
            rows=[r for r in p.plan(p.ROOT) if r["diagram"] in diagrams]
        self.assertEqual(len(rows),12)
        for family,(a,b,slots) in expected.items():
            group=[r for r in rows if r["family"]==family]
            self.assertEqual([r["diagram"] for r in group],[a,b])
            self.assertEqual(sum(r["slots"] for r in group),slots)
            self.assertTrue(all(r["route"]=="direct" and not r["synthesis_ready"] for r in group))
        with patch.object(p,"launch",return_value=2) as launch:
            self.assertEqual(p.execute(p.ROOT,rows,all_ready=True),2)
            self.assertEqual(launch.call_count,6)
            self.assertEqual({tuple(c.args[2]) for c in launch.call_args_list},{("--family",f) for f in expected})
            self.assertTrue(all(c.args[1]=="three_loop_direct_family_batch" and c.kwargs["guarded"] for c in launch.call_args_list))

    def test_registered_skips_even_with_approved_gap(self):
        rows=[row("Q10","Q10_full",p.DONE),row("Q50","Q10_full",p.DONE)]
        with patch.object(p.legacy,"plan",return_value=rows),patch.object(p,"projected_registry",return_value={}), \
             patch.object(p,"inspect_direct",side_effect=AssertionError("registered trace inspected")), \
             patch.object(p,"approved_state",side_effect=AssertionError("registered gap inspected")), \
             patch.object(p,"launch",side_effect=AssertionError("registered computation launched")):
            result=p.plan(p.ROOT,family="Q10_full")
            self.assertEqual(p.execute(p.ROOT,result),0)

    def test_direct_family_once_and_gap_stop(self):
        rows=[row("Q10","Q10_full","READY_TO_PREPARE"),row("Q50","Q10_full","READY_TO_RESUME_PROJECTION")]
        with patch.object(p,"launch",return_value=2) as launch:
            self.assertEqual(p.execute(p.ROOT,rows,all_ready=True),2)
            launch.assert_called_once_with(p.ROOT,"three_loop_direct_family_batch",["--family","Q10_full"],guarded=True,hours=None)

    def test_explicit_single_and_legacy(self):
        rows=[row("Q10","Q10_full","READY_TO_PREPARE")]
        with patch.object(p,"launch",return_value=0) as launch:
            self.assertEqual(p.execute(p.ROOT,rows,diagram="Q10"),0)
            launch.assert_called_once_with(p.ROOT,"three_loop_direct_family_batch",["--diagram","Q10"],guarded=True,hours=None)
        with patch.object(p,"launch",return_value=0) as launch:
            self.assertEqual(p.execute(p.ROOT,[row("Q01","Q01_full","READY_REGRESSION_PREFLIGHT_ONLY","legacy")],diagram="Q01",regression=True),0)
            launch.assert_called_once_with(p.ROOT,"three_loop_exact_coefficients",["--diagram","Q01","--regression"],guarded=True,hours=None)

    def test_approved_gap_not_nested_in_native_guard(self):
        rows=[row("Q10","Q10_full","READY_APPROVED_FAMILY_GAP","gap"),row("Q50","Q10_full","READY_APPROVED_FAMILY_GAP","gap")]
        with patch.object(p,"launch",return_value=0) as launch:
            self.assertEqual(p.execute(p.ROOT,rows,all_ready=True,hours=12),0)
            launch.assert_called_once_with(p.ROOT,"three_loop_family_gap_solve",["--family","Q10_full"],hours=12)
        with patch.object(p,"launch",side_effect=[0,0]) as launch:
            self.assertEqual(p.execute(p.ROOT,rows[:1],diagram="Q10"),0)
            self.assertEqual(launch.call_args_list[0].args[2],["--family","Q10_full","--solve-only"])
            self.assertNotIn("guarded",launch.call_args_list[0].kwargs)
            self.assertEqual(launch.call_args_list[1].args[2],["--diagram","Q10"])

    def test_unapproved_and_incomplete_skip(self):
        rows=[row("Q10","Q10_full","BLOCKED_GAP_REVIEW_REQUIRED"),row("Q50","Q10_full","BLOCKED_GAP_REVIEW_REQUIRED")]
        with patch.object(p,"launch",side_effect=AssertionError("unapproved gap launched")):
            self.assertEqual(p.execute(p.ROOT,rows),2)
            self.assertEqual(p.execute(p.ROOT,rows,all_ready=True),0)
        with patch.object(p,"launch",return_value=2) as launch:
            self.assertEqual(p.execute(p.ROOT,rows,refresh_review=True),2)
            launch.assert_called_once_with(p.ROOT,"three_loop_direct_family_batch",["--family","Q10_full"],guarded=True,hours=None)
        with patch.object(p,"launch",side_effect=AssertionError("incomplete family launched")):
            self.assertEqual(p.execute(p.ROOT,[row("Q10","Q10_full","READY_TO_PREPARE"),row("Q50","Q10_full","BLOCKED_PROJECTION_REVIEW")]),2)

    def test_fatal_failure_stops_next_family(self):
        rows=[row("Q10","Q10_full","READY_TO_PREPARE"),row("Q02","Q02_full","READY_TO_PREPARE")]
        with patch.object(p,"launch",return_value=1) as launch:
            self.assertEqual(p.execute(p.ROOT,rows,all_ready=True),1)
            launch.assert_called_once()

    def test_approved_preflight_and_interrupted_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/"candidate";folder.mkdir()
            with patch.object(p.gap,"preflight",return_value=(folder,)):
                self.assertEqual(p.approved_state(root,"Q10_full"),"READY_APPROVED_FAMILY_GAP")
                (folder/"tmp").mkdir()
                with self.assertRaises(ValueError):p.approved_state(root,"Q10_full")
                receipt=folder/p.gap.guard.RECEIPT
                receipt.write_text(json.dumps({"success":False,"reason":"stop","kira_returncode":1}),encoding="utf-8")
                with self.assertRaises(ValueError):p.approved_state(root,"Q10_full")
                receipt.write_text(json.dumps({"success":True,"reason":"kira_exit","kira_returncode":0}),encoding="utf-8")
                self.assertEqual(p.approved_state(root,"Q10_full"),"READY_AUDIT_SOLVED_GAP")

    def test_readonly_checkpoint_state_and_stale_signature(self):
        sig={"diagram":"Q10","basis":{"family":"Q10_full"}}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/"output/three_loop_coefficient_prepare/Q10"
            fp=p.core.digest(sig);folder=base/fp
            with patch.object(p.direct,"context",return_value=(sig,)):
                self.assertEqual(p.inspect_direct(root,"Q10",None)[0]["status"],"READY_TO_PREPARE")
                self.assertFalse(folder.exists())
                old=base/"old";old.mkdir(parents=True);(old/"scalar_projection.json").touch()
                with self.assertRaises(ValueError):p.inspect_direct(root,"Q10",None)
                (old/"scalar_projection.json").unlink()
                folder.mkdir();sc=folder/"scalar_projection.json";s={"diagram":"Q10","fingerprint":fp,"rows":[1],"rows_sha256":p.core.digest([1])}
                sc.write_bytes(p.direct.pa.formula.compact(s))
                self.assertEqual(p.inspect_direct(root,"Q10",None)[0]["status"],"READY_TO_RESUME_PROJECTION")
                crows=[{"indices":[0]*12}]
                cp=folder/"canonical_projection.json";cp.write_bytes(p.direct.pa.formula.compact({"diagram":"Q10","family":"Q10_full","fingerprint":fp,"rows":crows,"rows_sha256":p.core.digest(crows),"scalar_sha256":p.inv.sha(sc.read_bytes())}))
                rp=folder/"prepare_report.json";rp.write_bytes(p.direct.pa.formula.compact({"diagram":"Q10","fingerprint":fp,"signature":sig,"status":"DIRECT_FAMILY_DEMAND_READY","canonical_target_count":1,"canonical_projection_sha256":p.inv.sha(cp.read_bytes()),"scalar_projection_sha256":p.inv.sha(sc.read_bytes())}))
                self.assertEqual(p.inspect_direct(root,"Q10",None)[0]["status"],"READY_TO_REVIEW_REDUCTIONS")
                before=rp.read_bytes();sc.write_bytes(sc.read_bytes()+b" ")
                with self.assertRaises(ValueError):p.inspect_direct(root,"Q10",None)
                self.assertEqual(rp.read_bytes(),before)

    def test_plan_only_with_ready_job_and_pending_review_hint(self):
        rows=[row("Q10","Q10_full","READY_TO_PREPARE")]
        with patch.object(p,"plan",return_value=rows),patch.object(p,"launch",side_effect=AssertionError("plan executed job")):
            self.assertEqual(p.main(p.ROOT,p.parser().parse_args(["--diagram","Q10","--plan-only"])),0)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);family="Q10_full";folder=root/p.gap.reuse.OUT/family;folder.mkdir(parents=True)
            targets={"Q10":{(0,)*12}}
            coverage={"target_count":1,"closure":False,"unresolved_targets":[[0]*12]}
            r={"family":family,"status":"SAVED_FORM_CLOSURE_GAPS","diagrams":["Q10"],"coverage":coverage,
               "individual_coverage":{"Q10":coverage}}
            path=folder/("review_"+p.core.digest(r)+".json");path.write_bytes(p.direct.pa.formula.compact(r))
            self.assertEqual(p.pending_review(root,family,targets),path.relative_to(root).as_posix())
            self.assertIsNone(p.pending_review(root,family,{"Q50":{(0,)*12}}))

    def test_plan_routes_approved_only_after_preflight(self):
        raw=[row("Q10","Q10_full","BLOCKED_DIAGRAM_ADAPTER_NOT_IMPLEMENTED")]
        with patch.object(p.legacy,"plan",return_value=raw),patch.object(p,"projected_registry",return_value={}), \
             patch.object(p,"inspect_direct",return_value=({"status":"READY_TO_REVIEW_REDUCTIONS"},{(0,)*12})), \
             patch.object(p,"approved_state",side_effect=ValueError("missing pinned review")):
            self.assertEqual(p.plan(p.ROOT,diagram="Q10")[0]["status"],"BLOCKED_APPROVED_GAP_PREFLIGHT")
        with patch.object(p.legacy,"plan",return_value=raw),patch.object(p,"projected_registry",return_value={}), \
             patch.object(p,"inspect_direct",return_value=({"status":"READY_TO_REVIEW_REDUCTIONS"},{(0,)*12})), \
             patch.object(p,"approved_state",return_value="READY_APPROVED_FAMILY_GAP"):
            r=p.plan(p.ROOT,diagram="Q10")[0]
            self.assertEqual((r["status"],r["route"]),("READY_APPROVED_FAMILY_GAP","gap"))


if __name__=="__main__":
    unittest.main()
