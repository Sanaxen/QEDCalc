import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from examples import three_loop_q08_exact_reduction as e

class Q08ExactReductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=e.q.inv.ROOT;data=root/"data/three_loop_coefficient_demands/Q08"
        r,c,cls.keys,cls.masters,d,kin=e.q.approved(root,(data/"prepare_report.json").read_bytes(),
                                                 (data/"canonical_projection.json").read_bytes())
        cls.files,_=e.q.staged_files(d,kin,cls.keys,cls.masters)
        cls.raw=(root/e.PIN).read_bytes()

    def test_real_review_and_candidate(self):
        r=e.validate_review(self.raw,self.files,self.masters)
        self.assertEqual(len(r["historical_projects"]),5)
        self.assertEqual(r["mandatory_count"],215)
        self.assertTrue(all(x["config_match"] for x in r["historical_projects"]))
        with self.assertRaises(ValueError):
            e.validate_review(self.raw+b" ",self.files,self.masters)
        changed=dict(self.files);changed["jobs.yaml"]+=b" "
        with self.assertRaises(ValueError):
            e.validate_review(self.raw,changed,self.masters)

    def test_guard_time_optional(self):
        sys.path.insert(0,str(e.q.inv.ROOT/"scripts"))
        try:
            from exact_coefficient_kira_guard import stop_reason
            self.assertIsNone(stop_reason(100*10**9,999999,None))
            self.assertEqual(stop_reason(49*10**9,0,None),"disk_stop")
            self.assertEqual(stop_reason(100*10**9,7200,7200),"time_stop")
            self.assertEqual(stop_reason(100*10**9,0,None,True),"host_stop")
        finally:
            sys.path.pop(0)

    def test_audit_terminal_closure_and_failure(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp);res=p/"results"/e.q.F;res.mkdir(parents=True)
            receipt=p/e.RECEIPT
            receipt.write_text(json.dumps({"success":False,"reason":"disk_stop","kira_returncode":-15}))
            with self.assertRaises(ValueError):
                e.audit(p,self.keys,self.masters)
            receipt.write_text(json.dumps({"success":True,"reason":"kira_exit","kira_returncode":0}))
            def fk(k):
                return e.q.F+"("+",".join(map(str,k))+")"
            master=next(iter(self.masters))
            rows=[f"id {fk(k)} = {fk(master)}*(1);" for k in sorted(self.keys-self.masters)]
            form=res/("kira_"+e.q.TARGET_FILE+".inc")
            form.write_text("\n".join(rows)+"\n")
            result=e.audit(p,self.keys,self.masters)
            self.assertEqual(result["coverage"]["resolved_target_count"],215)
            self.assertTrue(result["coverage"]["closure"])
            self.assertFalse(result["exact_coefficient_synthesis_performed"])
            form.write_text("\n".join(rows[1:])+"\n")
            self.assertFalse(e.audit(p,self.keys,self.masters)["coverage"]["closure"])

if __name__=="__main__":
    unittest.main()
