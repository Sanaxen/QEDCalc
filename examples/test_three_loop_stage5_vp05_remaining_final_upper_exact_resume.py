import unittest
import tempfile,json
from pathlib import Path
from types import ModuleType, SimpleNamespace
from examples import three_loop_stage5_vp05_remaining_final_upper_exact_resume as m

class Cap(RuntimeError):pass

def fake_guard(initial=20*m.GIB):
    owner=ModuleType("test_dot_focus")
    owner.__dict__.update(PROCESS_CAP=m.OLD_CAP,COMMIT_RESERVE=2*m.GIB,Cap=Cap,
        v={"private_commit_bytes":100,"working_set_bytes":100,"system_commit_available_bytes":initial})
    exec("""
def enforce_host(v):
    if max(v["private_commit_bytes"],v["working_set_bytes"])>=PROCESS_CAP:raise Cap("process_memory")
    if v["system_commit_available_bytes"]<COMMIT_RESERVE:raise Cap("host_commit_reserve")
def check_host():
    enforce_host(v)
    return dict(v)
def memory_sample():return dict(v)
""",vars(owner))
    # Real import shape: copied constants, re-exported function objects.
    return SimpleNamespace(PROCESS_CAP=owner.PROCESS_CAP,COMMIT_RESERVE=owner.COMMIT_RESERVE,
        Cap=Cap,v=owner.v,check_host=owner.check_host,enforce_host=owner.enforce_host,
        memory_sample=owner.memory_sample,owner=owner)

def quiet(*args,**kwargs):pass

class ResumeBudgetTests(unittest.TestCase):
    def test_scoped_cap_and_restore(self):
        g=fake_guard();old=g.check_host
        with m.scoped_budget(g,quiet):
            self.assertEqual(g.PROCESS_CAP,8*m.GIB)
            self.assertEqual(g.owner.PROCESS_CAP,8*m.GIB)
            g.v["private_commit_bytes"]=3*m.GIB
            g.check_host()
        self.assertEqual(g.PROCESS_CAP,m.OLD_CAP)
        self.assertIs(g.check_host,old)
        self.assertEqual(g.owner.PROCESS_CAP,m.OLD_CAP)
        with self.assertRaisesRegex(Cap,"process_memory"):g.check_host()
    def test_process_cap_still_enforced(self):
        g=fake_guard()
        with self.assertRaisesRegex(Cap,"process_memory"):
            with m.scoped_budget(g,quiet):
                g.v["private_commit_bytes"]=8*m.GIB
                g.check_host()
        self.assertEqual(g.PROCESS_CAP,m.OLD_CAP)
    def test_reserve_still_enforced(self):
        g=fake_guard()
        with self.assertRaisesRegex(Cap,"host_commit_reserve"):
            with m.scoped_budget(g,quiet):
                g.v["system_commit_available_bytes"]=m.GIB
                g.check_host()
        self.assertEqual(g.PROCESS_CAP,m.OLD_CAP)
    def test_initial_headroom(self):
        g=fake_guard(9*m.GIB)
        with self.assertRaisesRegex(Cap,"initial_commit"):
            with m.scoped_budget(g,quiet):self.fail("unsafe start")
        self.assertEqual(g.PROCESS_CAP,m.OLD_CAP)
    def test_changed_policy_rejected(self):
        g=fake_guard();g.COMMIT_RESERVE=1
        with self.assertRaises(RuntimeError):
            with m.scoped_budget(g,quiet):self.fail("changed policy")
    def test_unexpected_defining_policy_rejected(self):
        g=fake_guard();g.owner.PROCESS_CAP=4*m.GIB
        with self.assertRaises(RuntimeError):
            with m.scoped_budget(g,quiet):self.fail("unexpected effective cap")
        self.assertEqual(g.owner.PROCESS_CAP,4*m.GIB)
    def test_real_reexport_binding(self):
        from examples import three_loop_stage5_vp05_203_coupled_witness as witness
        from examples import three_loop_stage5_vp05_202203_dot_focus as owner
        from unittest.mock import patch
        guard=witness.j
        self.assertIs(guard.check_host,owner.check_host)
        self.assertIs(guard.enforce_host,owner.enforce_host)
        v={"private_commit_bytes":100,"working_set_bytes":100,"system_commit_available_bytes":20*m.GIB}
        with patch.object(owner,"host_sample",side_effect=lambda:dict(v)):
            with m.scoped_budget(guard,quiet):
                v["private_commit_bytes"]=3*m.GIB
                guard.check_host()
                with self.assertRaisesRegex(owner.Cap,"process_memory"):
                    owner.enforce_host(dict(v,private_commit_bytes=8*m.GIB))
            self.assertEqual(owner.PROCESS_CAP,m.OLD_CAP)
            with self.assertRaisesRegex(owner.Cap,"process_memory"):guard.check_host()
    def test_checkpoint_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(RuntimeError):m.checkpoint_inventory(root)
            p=root/"sector237_1_test_checkpoint.json"
            p.write_text(json.dumps(dict(done=357,parts=[{}],fingerprint="test")),encoding="utf-8")
            self.assertEqual(m.checkpoint_inventory(root)[0]["done"],357)
    def test_original_proof_fingerprint(self):
        from examples import three_loop_stage5_vp05_remaining_final_upper_exact as proof
        self.assertIn(proof.file_hash(proof.__file__),m.PROOF_HASHES)

if __name__=="__main__":unittest.main()
