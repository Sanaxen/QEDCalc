import tempfile
import unittest
from pathlib import Path
import sympy as sp
from examples.three_loop_stage5_vp03_exact_union import audit_export,exact_coeff
from examples.test_three_loop_stage5_vp03_joint_union import fake
from examples.three_loop_stage5_vp03_joint_union import validate_inventory

class ExactTests(unittest.TestCase):
    def test_rational(self):
        d,z=sp.symbols("d z")
        self.assertEqual(exact_coeff("num(d+z)*den(d-2)"),(d+z)/(d-2))
    def test_reject_float(self):
        with self.assertRaises(ValueError):exact_coeff("0.5")
    def test_reject_unknown(self):
        with self.assertRaises(ValueError):exact_coeff("x+1")
    def test_complete_and_failures(self):
        plan=validate_inventory(fake())
        master=plan["preferred"];all_targets=plan["mandatory"]
        extras=sorted(set(all_targets)-set(master))
        form=lambda s:s.replace("[","(").replace("]",")")
        lines=[f"id {form(x)} = {form(master[0])}*num(d+z)*den(d-2);" for x in extras]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.inc"
            p.write_text("\n".join(lines),encoding="utf-8")
            a=audit_export(p,all_targets,master)
            self.assertTrue(a["all_extra_reduced"])
            self.assertEqual(a["covered"],20)
            p.write_text("\n".join(lines[:-1]),encoding="utf-8")
            self.assertFalse(audit_export(p,all_targets,master)["all_extra_reduced"])
            p.write_text("\n".join(lines+[lines[0]]),encoding="utf-8")
            with self.assertRaises(ValueError):audit_export(p,all_targets,master)
            p.write_text("\n".join(lines[:-1]+[f"id {form(extras[-1])} = {form(extras[0])};"]),encoding="utf-8")
            with self.assertRaises(ValueError):audit_export(p,all_targets,master)
            p.write_text("\n".join(lines[:-1]+[f"id {form(extras[-1])} = 0;"]),encoding="utf-8")
            self.assertTrue(audit_export(p,all_targets,master)["all_extra_reduced"])
            p.write_text("\n".join(lines[:-1]+[f"id {form(extras[-1])} = 1;"]),encoding="utf-8")
            with self.assertRaises(ValueError):audit_export(p,all_targets,master)
