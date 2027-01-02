"""Regression checks for the reviewed Q02/Q45 family gap."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples import three_loop_family_gap_solve as g


class FamilyGapSolveTest(unittest.TestCase):
    def test_reviewed_real_demand(self):
        root=g.inv.ROOT
        _,_,defs,cat,_=g.inv.load_scope(root)
        family="Q02_full"
        masters={g.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        targets={}
        for name in ("Q02","Q45"):
            a=g.inv.read_json(root/g.pa.REGISTRY.parent/(name+".json"))
            targets[name]={tuple(row["indices"]) for row in a["sections"]["canonical"]["rows"]}
        raw=(root/"data/three_loop_coefficient_demands/Q02_full/reuse_review.json").read_bytes()
        args=(targets,masters,defs["families"][family],defs["kinematics_yaml"])
        review,files,missing=g.reviewed(root,family,raw,*args)
        self.assertEqual(len(missing),377)
        self.assertEqual(review["gap_seed"],{"r":9,"s":4,"d":2})
        self.assertEqual(len(files[g.reuse.TARGET].splitlines()),408)
        with self.assertRaises(ValueError):
            g.reviewed(root,family,raw+b" ",*args)
        targets["Q45"].pop()
        with self.assertRaises(ValueError):
            g.reviewed(root,family,raw,*args)

    def test_q10_reviewed_real_demand(self):
        root=g.inv.ROOT
        _,_,defs,cat,_=g.inv.load_scope(root)
        family="Q10_full"
        masters={g.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        targets={}
        for name in ("Q10","Q50"):
            a=g.inv.read_json(root/g.pa.REGISTRY.parent/(name+".json"))
            targets[name]={tuple(row["indices"]) for row in a["sections"]["canonical"]["rows"]}
        raw=(root/"data/three_loop_coefficient_demands/Q10_full/reuse_review.json").read_bytes()
        args=(targets,masters,defs["families"][family],defs["kinematics_yaml"])
        review,files,missing=g.reviewed(root,family,raw,*args)
        self.assertEqual(len(missing),152)
        self.assertEqual(review["gap_seed"],{"r":9,"s":4,"d":2})
        self.assertEqual(len(files[g.reuse.TARGET].splitlines()),165)
        self.assertEqual(targets["Q10"],targets["Q50"])
        self.assertEqual(len(targets["Q10"]&masters),2)
        with self.assertRaises(ValueError):
            g.reviewed(root,family,raw+b" ",*args)
        targets["Q50"].pop()
        with self.assertRaises(ValueError):
            g.reviewed(root,family,raw,*args)

    def test_q07_reviewed_real_demand(self):
        root=g.inv.ROOT;family="Q07_full"
        _,_,defs,cat,_=g.inv.load_scope(root)
        masters={g.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        targets={name:{tuple(row["indices"]) for row in g.inv.read_json(root/g.pa.REGISTRY.parent/(name+".json"))["sections"]["canonical"]["rows"]}
                 for name in ("Q07","Q47")}
        raw=(root/"data/three_loop_coefficient_demands/Q07_full/reuse_review.json").read_bytes()
        args=(targets,masters,defs["families"][family],defs["kinematics_yaml"])
        review,files,missing=g.reviewed(root,family,raw,*args)
        self.assertEqual(len(missing),388)
        self.assertEqual(review["gap_seed"],{"r":9,"s":4,"d":2})
        self.assertEqual(len(files[g.reuse.TARGET].splitlines()),418)
        self.assertEqual(targets["Q07"],targets["Q47"])
        self.assertEqual(len(targets["Q07"]&masters),12)
        with self.assertRaises(ValueError):g.reviewed(root,family,raw+b" ",*args)
        targets["Q47"].pop()
        with self.assertRaises(ValueError):g.reviewed(root,family,raw,*args)

    def test_q22_reviewed_real_demand(self):
        root=g.inv.ROOT;family="Q22_full"
        _,_,defs,cat,_=g.inv.load_scope(root)
        masters={g.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        targets={name:{tuple(row["indices"]) for row in g.inv.read_json(root/g.pa.REGISTRY.parent/(name+".json"))["sections"]["canonical"]["rows"]}
                 for name in ("Q22","Q25")}
        raw=(root/"data/three_loop_coefficient_demands/Q22_full/reuse_review.json").read_bytes()
        args=(targets,masters,defs["families"][family],defs["kinematics_yaml"])
        review,files,missing=g.reviewed(root,family,raw,*args)
        self.assertEqual(len(missing),418)
        self.assertEqual(review["gap_seed"],{"r":9,"s":3,"d":2})
        self.assertEqual(len(files[g.reuse.TARGET].splitlines()),448)
        self.assertEqual(targets["Q22"],targets["Q25"])
        self.assertEqual(len(targets["Q22"]&masters),7)
        with self.assertRaises(ValueError):g.reviewed(root,family,raw+b" ",*args)
        targets["Q25"].pop()
        with self.assertRaises(ValueError):g.reviewed(root,family,raw,*args)

    def test_q18_reviewed_real_demand(self):
        root=g.inv.ROOT;family="Q18_full"
        _,_,defs,cat,_=g.inv.load_scope(root)
        masters={g.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        targets={name:{tuple(row["indices"]) for row in g.inv.read_json(root/g.pa.REGISTRY.parent/(name+".json"))["sections"]["canonical"]["rows"]}
                 for name in ("Q18","Q38")}
        raw=(root/"data/three_loop_coefficient_demands/Q18_full/reuse_review.json").read_bytes()
        args=(targets,masters,defs["families"][family],defs["kinematics_yaml"])
        review,files,missing=g.reviewed(root,family,raw,*args)
        self.assertEqual(len(missing),379)
        self.assertEqual(review["gap_seed"],{"r":9,"s":3,"d":1})
        self.assertEqual(len(files[g.reuse.TARGET].splitlines()),415)
        self.assertEqual(targets["Q18"],targets["Q38"])
        self.assertEqual(len(targets["Q18"]&masters),17)
        with self.assertRaises(ValueError):g.reviewed(root,family,raw+b" ",*args)
        targets["Q38"].pop()
        with self.assertRaises(ValueError):g.reviewed(root,family,raw,*args)

    def test_q09_reviewed_real_demand(self):
        root=g.inv.ROOT;family="Q09_full"
        _,_,defs,cat,_=g.inv.load_scope(root)
        masters={g.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        targets={name:{tuple(row["indices"]) for row in g.inv.read_json(root/g.pa.REGISTRY.parent/(name+".json"))["sections"]["canonical"]["rows"]}
                 for name in ("Q09","Q49")}
        raw=(root/"data/three_loop_coefficient_demands/Q09_full/reuse_review.json").read_bytes()
        args=(targets,masters,defs["families"][family],defs["kinematics_yaml"])
        review,files,missing=g.reviewed(root,family,raw,*args)
        self.assertEqual(len(missing),369)
        self.assertEqual(review["gap_seed"],{"r":9,"s":3,"d":2})
        self.assertEqual(len(files[g.reuse.TARGET].splitlines()),401)
        self.assertEqual(targets["Q09"],targets["Q49"])
        self.assertEqual(len(targets["Q09"]&masters),12)
        with self.assertRaises(ValueError):g.reviewed(root,family,raw+b" ",*args)
        targets["Q49"].pop()
        with self.assertRaises(ValueError):g.reviewed(root,family,raw,*args)

    def test_q05_reviewed_real_demand(self):
        root=g.inv.ROOT;family="Q05_full"
        _,_,defs,cat,_=g.inv.load_scope(root)
        masters={g.inv.parse_key(k,family) for k in next(c for c in cat["families"] if c["family"]==family)["masters"]}
        targets={name:{tuple(row["indices"]) for row in g.inv.read_json(root/g.pa.REGISTRY.parent/(name+".json"))["sections"]["canonical"]["rows"]}
                 for name in ("Q05","Q42")}
        raw=(root/"data/three_loop_coefficient_demands/Q05_full/reuse_review.json").read_bytes()
        args=(targets,masters,defs["families"][family],defs["kinematics_yaml"])
        review,files,missing=g.reviewed(root,family,raw,*args)
        self.assertEqual(len(missing),402)
        self.assertEqual(review["gap_seed"],{"r":9,"s":3,"d":3})
        self.assertEqual(len(files[g.reuse.TARGET].splitlines()),433)
        self.assertEqual(targets["Q05"],targets["Q42"])
        self.assertEqual(len(targets["Q05"]&masters),14)
        with self.assertRaises(ValueError):g.reviewed(root,family,raw+b" ",*args)
        targets["Q42"].pop()
        with self.assertRaises(ValueError):g.reviewed(root,family,raw,*args)

    def test_check_and_solve_sequence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);project=root/"candidate";project.mkdir()
            scope=(project,{}, {1},(2,),{}, "")
            with patch.object(g,"preflight",return_value=scope), patch.object(g.guard,"launch",return_value=0) as launch, patch.object(g,"audit",return_value=True) as audit, patch.object(g.subprocess,"call",return_value=0) as synth:
                self.assertEqual(g.main(root,"Q02_full",check_only=True),0)
                launch.assert_not_called();audit.assert_not_called();synth.assert_not_called()
                self.assertEqual(g.main(root,"Q02_full"),0)
                launch.assert_called_once_with(root,project,None)
                audit.assert_called_once()
                self.assertIn("Q02_full",synth.call_args.args[0])
                (project/g.guard.RECEIPT).touch()
                launch.reset_mock();synth.reset_mock()
                self.assertEqual(g.main(root,"Q02_full",solve_only=True),0)
                launch.assert_not_called();synth.assert_not_called()
                audit.return_value=False
                self.assertEqual(g.main(root,"Q02_full"),2)
                synth.assert_not_called()

    def test_guard_failure_preserves_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(g,"preflight",return_value=(root,{}, {1},(2,),{}, "")), patch.object(g.guard,"launch",return_value=1), patch.object(g,"audit") as audit, patch.object(g.subprocess,"call") as synth:
                with self.assertRaises(ValueError):
                    g.main(root,"Q02_full")
                audit.assert_not_called();synth.assert_not_called()


if __name__=="__main__":
    unittest.main()
