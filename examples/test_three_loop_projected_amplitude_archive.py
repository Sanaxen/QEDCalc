import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import sympy as sp
from examples import three_loop_projected_amplitude_archive as a
from three_loop import exact_master_coefficient_api as core


class ProjectedAmplitudeArchiveTest(unittest.TestCase):
    def setUp(self):
        self.d,self.z=sp.symbols("d z")
        self.field=core.ExactField(("d","z"),((101,3,5),(103,7,11),(107,13,17)))
        self.k1=(1,)*9+(0,)*3
        self.k2=(1,)*8+(0,)*4

    def fixture(self,root):
        (root/"input.tex").write_bytes(b"test\r\n")
        formal={"path":"input.tex","sha256":a.inv.sha(b"test\n")}
        s=a.formal_source(root,formal)
        native=a.rows_from_pairs(self.field,[(self.k1,self.d/(self.z+1)),(self.k2,-self.d/(self.z+1))])
        for row in native:
            row["numerator_powers"]=[x-y for x,y in zip(self.k1,row["indices"])]
        def expand(k):
            targets=[SimpleNamespace(kira_indices=self.k1,coefficient=sp.Integer(1))]
            if k==self.k1:
                targets.append(SimpleNamespace(kira_indices=self.k2,coefficient=self.z))
            return SimpleNamespace(terms=targets)
        canonical,bridge=a.bridge_rows(self.field,native,expand,{self.k1,self.k2},3)
        nd={"seed":list(self.k1),"denominators":[{"slot":1,"expression":"x","latex":"x"}],
            "bridge":{"kira_to_native_physical":[1],"native_ISP_in_canonical_coordinates":["x"],"mass_convention":"test"}}
        return a.build_archive("Q01",{"basis_id":"test"},{"propagators":[{"momentum":"k","mass":"m2"}]},
            formal,{},SimpleNamespace(a=self.d,b=self.z),self.field,[s],{"source_kind":"synthetic"},
            native=native,native_def=nd,canonical=canonical,bridge=bridge)

    def test_exact_bridge_cancellation_and_mirror(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);obj=self.fixture(root);field=a.validate(obj)
            rows={tuple(r["indices"]):r for r in obj["sections"]["canonical"]["rows"]}
            self.assertFalse(rows[self.k1]["nonzero"])
            self.assertEqual(field.decode(rows[self.k2]["rational"]),field.exact(self.d*self.z/(self.z+1)))
            dest,manifest=a.materialize(obj,root/"out",volume_size=1)
            self.assertEqual(manifest["counts"],{"native":2,"canonical":2})
            self.assertEqual(manifest["formula_roundtrip_matches"],4)
            self.assertEqual(json.loads((dest/"Q01.json").read_bytes()),obj)
            self.assertEqual(a.materialize(obj,root/"out",1),(dest,manifest))
            (dest/"Q01.md").write_text("conflict",encoding="utf-8")
            with self.assertRaises(ValueError):
                a.materialize(obj,root/"out",1)

    def test_source_and_bridge_tampering(self):
        with TemporaryDirectory() as tmp:
            obj=self.fixture(Path(tmp))
            for issue in ("source","bridge"):
                bad=copy.deepcopy(obj)
                if issue=="source":
                    bad["sources"][0]["bytes_base64"]="eA=="
                else:
                    bad["bridge_contributions"][0]["terms"][0]["rational"]=self.field.encode(self.field.exact(2))
                bad["fingerprint"]=core.digest({k:v for k,v in bad.items() if k!="fingerprint"})
                with self.assertRaises(ValueError):
                    a.validate(bad)

    def test_missing_bridge_target(self):
        with self.assertRaises(ValueError):
            a.bridge_rows(self.field,a.rows_from_pairs(self.field,[(self.k1,self.d)]),
                lambda k:SimpleNamespace(terms=[SimpleNamespace(kira_indices=self.k1,coefficient=1)]),{self.k2},1)

    def test_scalar_archive_format(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);obj=self.fixture(root)
            field=self.field
            sections=obj["sections"]
            sections.pop("native")
            obj["bridge_contributions"]=None
            obj["diagram"]="Q08"
            obj["provenance"]["coordinate_conversion"]={"seed":list(self.k1)}
            sections["scalar"]={"coordinate":{"atoms":["S"]*12},"rows":[{"indices":[0]*12,"rational":field.encode(field.exact(self.d))}]}
            obj["fingerprint"]=core.digest({k:v for k,v in obj.items() if k!="fingerprint"})
            dest,m=a.materialize(obj,root/"out")
            self.assertEqual(m["counts"],{"canonical":2,"scalar":1})
            self.assertIn("Saved scalar polynomial",(dest/"Q08.md").read_text(encoding="utf-8"))


if __name__=="__main__":
    unittest.main()
