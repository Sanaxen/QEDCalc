import tempfile
import unittest
from pathlib import Path
from examples import three_loop_stage5_vp03_residual_union as r
from examples.test_three_loop_stage5_vp03_joint_union import fake
from examples.three_loop_stage5_vp03_joint_union import validate_inventory

class ResidualTests(unittest.TestCase):
    def test_frontier_and_chain(self):
        plan=validate_inventory(fake())
        master=plan["preferred"];original=plan["mandatory"]
        extras=sorted(set(original)-set(master))
        missing="VP03_full[0,0,1,2,2,1,-1,0,0,0,0,0]"
        form=lambda x:x.replace("[","(").replace("]",")")
        lines=[f"id {form(x)} = {form(master[0])};" for x in extras[1:]]
        lines.append(f"id {form(extras[0])} = {form(missing)}*2;")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.inc"
            p.write_text("\n".join(lines),encoding="utf-8")
            a=r.analyze(p,original,master,original)
            self.assertEqual((a["covered"],a["frontier"]),(19,[missing]))
            expanded=r.expansion_plan(plan,a)
            self.assertEqual((expanded["seed"],len(expanded["mandatory"])),("r9s4d2",38))
            p.write_text("\n".join(lines+[f"id {form(missing)} = {form(master[0])}*3;"]),encoding="utf-8")
            a=r.analyze(p,expanded["mandatory"],master,original)
            self.assertTrue(a["all_extra_reduced"])
            self.assertEqual(a["original_rules"][extras[0]]["terms"][0]["coefficient"],"6")
            p.write_text("\n".join(lines+[f"id {form(missing)} = {form(extras[0])};"]),encoding="utf-8")
            with self.assertRaises(ValueError):r.analyze(p,expanded["mandatory"],master,original)
            p.write_text("\n".join(lines[:-1]),encoding="utf-8")
            a=r.analyze(p,original,master,original)
            self.assertEqual(a["missing_original_rules"],[extras[0]])
            with self.assertRaises(ValueError):r.expansion_plan(plan,a)

    def test_outside_seed(self):
        plan=validate_inventory(fake())
        with self.assertRaises(ValueError):
            r.expansion_plan(plan,{"missing_original_rules":[],"frontier":["VP03_full[0,0,5,2,2,1,0,0,0,0,0,0]"]})

    def test_no_frontier(self):
        with self.assertRaises(ValueError):
            r.expansion_plan(validate_inventory(fake()),{"missing_original_rules":[],"frontier":[]})
