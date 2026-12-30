"""Native exact field and independent modular replay regression tests."""
import tempfile
from pathlib import Path
import unittest

import sympy as sp
from examples import three_loop_q01_exact_replay as r


class ReplayTests(unittest.TestCase):
    def test_exact_field_codec_and_sum(self):
        d,m,z = r.SYMBOLS
        terms = [r.FIELD.from_sympy((d+m)/(z+1)),
                 r.FIELD.from_sympy((d-m)/(z+1)),
                 r.FIELD.from_sympy(-2*d/(z+1))]
        self.assertEqual(r.pairwise_sum(terms), r.FIELD.zero)
        for term in terms + [r.FIELD.zero, r.FIELD.one]:
            self.assertEqual(r.decode(r.encode(term)), term)
        with self.assertRaises(ValueError):
            r.decode({"numerator": [], "denominator":[]})

    def test_independent_numeric_graph_with_nested_rule_and_zero(self):
        d,m,z = r.SYMBOLS
        rules = {"target": ((m+1,"lower"),(d,"zero")),
                 "lower": ((1/(z+1),"master"),(d,"master"))}
        expected = (m+1)*(1/(z+1)+d)
        for point in r.POINTS:
            ev = r.modular_evaluator(point)
            get = r.resolve_numeric({"master"}, rules, {"zero"}, ev, point[0])
            self.assertEqual(get("target")["master"],r.field_mod(r.FIELD.from_sympy(expected),point))
            self.assertEqual(get("zero"),{})
        with self.assertRaises(ValueError):
            get("unknown")

    def test_checkpoint_resume_and_tamper(self):
        d,m,z = r.SYMBOLS
        value = r.FIELD.from_sympy((d+m)/(z+1))
        mod = [r.modular_evaluator(p)((d+m)/(z+1)) for p in r.POINTS]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"chunk.json"
            self.assertEqual(r.checkpoint(path,{"key":1},mod,lambda:value),(value,False))
            self.assertEqual(r.checkpoint(path,{"key":1},mod,lambda:self.fail("recomputed")),(value,True))
            payload = r.inv.read_json(path)
            payload["value"]["numerator"][0][1]="9"
            r.atomic_json(path,payload)
            with self.assertRaises(ValueError):
                r.checkpoint(path,{"key":1},mod,lambda:value)
            payload["sha256"]=r.digest(payload["value"])
            r.atomic_json(path,payload)
            with self.assertRaises(ValueError):
                r.checkpoint(path,{"key":1},mod,lambda:value)

    def test_singular_and_bad_expression_fail_closed(self):
        d,m,z=r.SYMBOLS
        ev=r.modular_evaluator(r.POINTS[0])
        with self.assertRaises(ValueError):
            ev(1/(d-17))
        with self.assertRaises(ValueError):
            ev(sp.sin(d))
        with self.assertRaises(ValueError):
            r.check_mod(r.FIELD.one,[0,0,0])


if __name__ == "__main__":
    unittest.main()
