import hashlib
import json
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from three_loop import master_basis_api as api
from three_loop import master_basis_correction_policy as policy
from three_loop import registered_basis_definition as defs


def fixture(f, data, cat):
    r = data["families"][f]
    n = r["physical_count"]
    props = defs.ordered_propagators(r)
    return api.FamilySpec(
        family_id=f, representative=f.removesuffix("_full"),
        diagrams=tuple(cat[f]["diagram_ids"]), topology_family="fixture",
        propagators=props, top_sector=r["top_sector"], unique_physical_count=n,
        auxiliary_names=tuple("(" + p.momentum + ")^2" for p in props[n:]),
        raw_to_unique=tuple(range(1, n+1)), duplicate_groups=(),
        baseline_seed=api.Seed(n,3,0), master_basis_id=r["basis_id"])


class RegisteredBasisDefinitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = defs.load_definitions()
        cls.cat = policy.load_catalogue()

    def test_all_registered_definitions_bound(self):
        self.assertEqual(len(self.data["families"]),45)
        self.assertEqual(sum(len(r["propagators"]) for r in self.data["families"].values()),540)
        self.assertEqual(sum(len(c["masters"]) for c in self.cat.values()),3849)
        for f in self.cat:
            s = fixture(f,self.data,self.cat)
            self.assertEqual(len(defs.validate_spec(s,self.data)),64)
            self.assertEqual(defs.bind_topology_spec(s,self.data),s)

    def q01(self):
        registered = fixture("Q01_full",self.data,self.cat)
        # Topology-generator order is explicit, independent of the production data.
        generic = replace(registered,propagators=tuple(registered.propagators[i]
                          for i in (0,4,1,5,2,3,6,7,8,9,10,11)))
        return registered,generic

    def test_q01_binding_and_raw_line_map(self):
        registered, generic = self.q01()
        bound=defs.bind_topology_spec(generic,self.data)
        self.assertEqual(bound.propagators,registered.propagators)
        self.assertEqual(bound.raw_to_unique,(1,5,2,6,3,4,7,8,9))
        for raw_i, pos in enumerate(bound.raw_to_unique):
            self.assertEqual(bound.propagators[pos-1],generic.propagators[raw_i])
        self.assertEqual(hashlib.sha256(api.render_integralfamilies_yaml(bound).encode()).hexdigest(),
                         "253433b318dd5c3ebe78d915cc489078803af7720969ef97d7e683199fd974c6")

    def test_q01_explicit_conversion_all_60(self):
        registered,generic=self.q01()
        # Use asymmetric synthetic indices to catch inverse permutation errors.
        marker="Q01_full[1,2,3,4,5,6,7,8,9,10,11,12]"
        self.assertEqual(defs.convert_integral(marker,registered,generic),
                         "Q01_full[1,5,2,6,3,4,7,8,9,10,11,12]")
        for key in self.cat["Q01_full"]["masters"]:
            converted=defs.convert_integral(key,registered,generic)
            self.assertEqual(defs.convert_integral(converted,generic,registered),key)
            _,a=api.parse_integral(key)
            _,b=api.parse_integral(converted)
            self.assertEqual(dict(zip(registered.propagators,a)),dict(zip(generic.propagators,b)))

    def test_reject_bad_spec_before_export(self):
        registered,generic=self.q01()
        with self.assertRaises(ValueError):
            api.load_registered_master_basis("Q01_full",spec=generic)
        self.assertEqual(api.load_registered_master_basis("Q01_full",spec=registered),
                         tuple(self.cat["Q01_full"]["masters"]))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"project"
            root.mkdir()
            out=root/"results"
            out.mkdir()
            marker=out/"keep.txt"
            marker.write_text("protected")
            with self.assertRaises(ValueError):
                api.export_kira_project(generic,root)
            self.assertEqual(marker.read_text(),"protected")
            self.assertFalse((root/"config").exists())
            api.export_kira_project(registered,root,clean=False)
            manifest=json.loads((root/"qedcalc_master_basis_manifest.json").read_text())
            self.assertEqual(manifest["registered_definition_sha256"],
                             defs.fingerprint("Q01_full",self.data))

    def test_combined_basis_interface(self):
        registered,_=self.q01()
        with patch.object(api,"build_family_spec",return_value=registered):
            bundle=api.load_registered_basis("Q01_full")
        self.assertEqual(bundle.spec,registered)
        self.assertEqual(bundle.masters,tuple(self.cat["Q01_full"]["masters"]))
        self.assertEqual(bundle.definition_sha256,defs.fingerprint("Q01_full",self.data))

    def test_existing_incompatible_project_is_not_overwritten(self):
        registered,generic=self.q01()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            api.export_kira_project(registered,root,clean=False)
            self.assertEqual(defs.validate_project(root,registered),
                             defs.fingerprint("Q01_full",self.data))
            path=root/"config/integralfamilies.yaml"
            prior=api.render_integralfamilies_yaml(generic)
            path.write_text(prior,encoding="utf-8")
            with self.assertRaises(ValueError):
                api.export_kira_project(registered,root)
            self.assertEqual(path.read_text(),prior)
            with self.assertRaises(ValueError):
                defs.validate_project(root,registered)

    def test_reject_non_permutation(self):
        registered,generic=self.q01()
        bad=replace(generic,propagators=(api.PropagatorSpec("k-p-q","0"),)+generic.propagators[1:])
        with self.assertRaises(ValueError):
            defs.bind_topology_spec(bad,self.data)
        with self.assertRaises(ValueError):
            defs.convert_integral(self.cat["Q01_full"]["masters"][0],registered,bad)
        cross=fixture("Q02_full",self.data,self.cat)
        with self.assertRaises(ValueError):
            defs.convert_integral(self.cat["Q01_full"]["masters"][0],registered,cross)

    def test_tampered_file_fails(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/defs.DEFINITIONS_REL
            path.parent.mkdir()
            path.write_bytes((defs.ROOT/defs.DEFINITIONS_REL).read_bytes()+b"\n")
            with self.assertRaises(ValueError):
                defs.load_definitions(d)


if __name__ == "__main__":
    unittest.main()
