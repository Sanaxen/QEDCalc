import json
import unittest
from examples.three_loop_stage5_vp05_s_local_candidate_check import compare,fmt,jobs,GAPS,DEFERRED
class Tests(unittest.TestCase):
    def test_exact_sector_and_lower(self):
        a=(1,1)+(0,)*10;b=(1,)+(0,)*11
        r=compare({"targets":[fmt(a)],"sector":3},[fmt(a),fmt(b)],{a,b})
        self.assertTrue(r["exact_sector_match"])
        self.assertFalse(r["outside_global_candidates"])
    def test_missing_extra(self):
        a=(1,1)+(0,)*10;b=(2,1)+(0,)*10
        r=compare({"targets":[fmt(a)],"sector":3},[fmt(b)],{a})
        self.assertFalse(r["exact_sector_match"])
        self.assertEqual(r["missing"],[fmt(a)])
        self.assertEqual(r["same_sector_extra"],[fmt(b)])
    def test_plan(self):
        def k(s):return tuple(int(bool(s&(1<<i))) for i in range(12))
        masters={k(s) for s in GAPS}
        masters.update(k(s) for s in range(1,4096) if s not in GAPS and len(masters)<63)
        plan=jobs(masters,GAPS)
        self.assertEqual({x["sector"] for x in plan},GAPS-DEFERRED)
        self.assertTrue(all(x["seed"]==[min(8,x["sector"].bit_count()+2),6,2] for x in plan))
        self.assertTrue(all(set(x["targets"])<=set(x["preferred"]) for x in plan))

class RebootTests(unittest.TestCase):
    def test_archive_stale_controller(self):
        import tempfile,os,time
        from pathlib import Path
        from examples.three_loop_stage5_vp05_s_local_candidate_check import recover_controller
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"controller.lock";p.write_text("123\n")
            boot=time.time()-10;os.utime(p,(boot-5,boot-5))
            event=recover_controller(p,boot)
            self.assertFalse(p.exists())
            self.assertEqual(Path(event["archive"]).read_text(),"123\n")
    def test_current_lock_refused(self):
        import tempfile,time
        from pathlib import Path
        from examples.three_loop_stage5_vp05_s_local_candidate_check import recover_controller
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"controller.lock";p.write_text("123\n")
            with self.assertRaises(RuntimeError):recover_controller(p,time.time()-10)
            self.assertTrue(p.exists())
    def test_incomplete_project_preserved(self):
        import tempfile,time,os
        from pathlib import Path
        from examples.three_loop_stage5_vp05_s_local_candidate_check import recover_project
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"project";p.mkdir();(p/"tmp").mkdir()
            raw=p/"tmp"/"data";raw.write_bytes(b"partial")
            lock=p/"standard_guard_running.lock";lock.write_text("123")
            boot=time.time()-10
            for q in (p,raw,lock):os.utime(q,(boot-5,boot-5))
            event=recover_project(p,boot,{})[0]
            self.assertFalse(p.exists())
            self.assertEqual((Path(event["archive"])/"tmp"/"data").read_bytes(),b"partial")
    def test_completed_receipt_not_archived(self):
        import tempfile,time,os
        from pathlib import Path
        from examples.three_loop_stage5_vp05_s_local_candidate_check import recover_project
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"project";p.mkdir()
            rec=p/"standard_guard_exit.json";rec.write_text('{"success":true}')
            lock=p/"standard_guard_running.lock";lock.write_text("123")
            boot=time.time()-10
            for q in (p,rec,lock):os.utime(q,(boot-5,boot-5))
            event=recover_project(p,boot,{})[0]
            self.assertTrue(rec.exists())
            self.assertFalse(lock.exists())
            self.assertTrue(Path(event["archive"]).exists())
    def test_interrupted_current_boot_refused(self):
        import tempfile,time
        from pathlib import Path
        from examples.three_loop_stage5_vp05_s_local_candidate_check import recover_project
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"project";p.mkdir();(p/"tmp").mkdir()
            with self.assertRaises(RuntimeError):recover_project(p,time.time()-10,{})
            self.assertTrue(p.exists())
    def test_valid_prepared_project_reused(self):
        import tempfile,time
        from pathlib import Path
        from examples.three_loop_stage5_vp05_s_local_candidate_check import recover_project,INPUTS,LINK_SHA,digest
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"project";p.mkdir()
            for name in INPUTS:
                q=p/name;q.parent.mkdir(exist_ok=True,parents=True);q.write_text("input")
            item={"sector":205}
            (p/"local_input_receipt.json").write_text(json.dumps({"item":item,"link_sha256":LINK_SHA,"inputs":{f:digest(p/f) for f in INPUTS}}))
            self.assertEqual(recover_project(p,time.time()-10,item),[])
            self.assertTrue(p.exists())
