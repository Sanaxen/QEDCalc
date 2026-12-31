import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples import three_loop_q08_reduction_review as q

class Q08ReductionReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=q.inv.ROOT/"data/three_loop_coefficient_demands/Q08"
        cls.raw=(path/"prepare_report.json").read_bytes()
        cls.canonical=(path/"canonical_projection.json").read_bytes()
        cls.r,cls.c,cls.keys,cls.masters,cls.definition,cls.kin=q.approved(q.inv.ROOT,cls.raw,cls.canonical)

    def test_actual_approved_demand_and_seed(self):
        self.assertEqual((len(self.keys),len(self.masters),len(self.keys&self.masters),len(self.keys|self.masters)),(207,12,4,215))
        files,maxima=q.staged_files(self.definition,self.kin,self.keys,self.masters)
        self.assertEqual(maxima,(9,2,2))
        self.assertEqual(len(files[q.TARGET_FILE].splitlines()),215)
        self.assertEqual(files[q.TARGET_FILE],q.target_bytes(self.keys|self.masters))
        self.assertIn(b"r: 9, s: 3, d: 2",files["jobs.yaml"])
        self.assertIn(b"run_firefly: true",files["jobs.yaml"])

    def test_tamper_rejected(self):
        with self.assertRaises(ValueError):
            q.approved(q.inv.ROOT,self.raw,self.canonical+b" ")

    def test_immutable_project_and_config(self):
        files,_=q.staged_files(self.definition,self.kin,self.keys,self.masters)
        with TemporaryDirectory() as tmp:
            root=Path(tmp);project=root/"project"
            q.write_immutable(project,files)
            q.write_immutable(project,files)
            self.assertTrue(q.compare_config(project,self.definition,self.kin))
            f=project/"config/integralfamilies.yaml";f.write_bytes(f.read_bytes().replace(b"k-p-q",b"k+p-q"))
            self.assertFalse(q.compare_config(project,self.definition,self.kin))
            with self.assertRaises(ValueError):
                q.write_immutable(project,files)

    def test_registered_config_pin_and_crlf_without_yaml(self):
        files,_=q.staged_files(self.definition,self.kin,self.keys,self.masters)
        self.assertEqual(q.inv.sha(files["config/integralfamilies.yaml"]),
                         self.definition["source_config_sha256"])
        with TemporaryDirectory() as tmp:
            project=Path(tmp)/"project"
            q.write_immutable(project,files)
            for name in ("config/integralfamilies.yaml","config/kinematics.yaml"):
                p=project/name
                p.write_bytes(p.read_bytes().replace(b"\n",b"\r\n"))
            self.assertTrue(q.compare_config(project,self.definition,self.kin))
            p=project/"config/kinematics.yaml"
            p.write_bytes(p.read_bytes().replace(b"-z*m2/2",b"z*m2/2"))
            self.assertFalse(q.compare_config(project,self.definition,self.kin))
            bad=dict(self.definition,source_config_sha256="0"*64)
            with self.assertRaises(ValueError):
                q.compare_config(project,bad,self.kin)

    def test_missing_project_and_master_inventory(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);project=root/"project";result=project/"results/Q08_full"
            rec={"project":"project","result_dir":"project/results/Q08_full"}
            self.assertFalse(q.inspect_project(root,rec,self.definition,self.kin,self.keys,self.masters)["exists"])
            files,_=q.staged_files(self.definition,self.kin,self.keys,self.masters)
            q.write_immutable(project,files);result.mkdir(parents=True)
            (result/"masters").write_bytes(q.target_bytes(self.masters))
            (result/"kira.db").write_bytes(b"dummy: cannot prove coverage")
            report=q.inspect_project(root,rec,self.definition,self.kin,self.keys,self.masters)
            self.assertTrue(report["config_match"])
            self.assertTrue(report["master_lists"][0]["matches_registered"])
            self.assertEqual(report["form_reviews"],[])
            self.assertTrue(any(x["path"].endswith("kira.db") for x in report["runtime_files"]))

if __name__=="__main__":
    unittest.main()
