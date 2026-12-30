"""Common API algebraic and orchestration tests, independent of host Kira."""
import dataclasses
import tempfile
from pathlib import Path
import unittest
import sympy as sp

from three_loop import exact_master_coefficient_api as api


class CommonExactTests(unittest.TestCase):
    def fixture(self, diagram="T01"):
        d,z=sp.symbols("d z")
        m1,m2,t1,t2,zero=((i,0) for i in range(5))
        return api.CoefficientJob(diagram,"T_full","T_basis",(m1,m2),("d","z"),
            ((101,7,11),(103,9,13),(107,11,17)),4,frozenset((t1,t2,zero,m2)),
            {t1:((d,1),(z,1)),t2:((1,2),),zero:((d,1),),m2:((d,1),(-d,1))},
            {t1:((1/(z+1),m1),),t2:((d,t1),)},frozenset((zero,)),{"source":"synthetic"})

    def test_common_synthesis_independent_audit_and_resume(self):
        job=self.fixture()
        d,z=sp.symbols("d z")
        field=api.ExactField(job.symbols,job.points)
        expected=field.exact((3*d+z)/(z+1))
        reference=[{"master_number":i,"indices":list(k),"rational":field.encode(v)}
                   for i,(k,v) in enumerate(zip(job.masters,(expected,field.field.zero)),1)]
        with tempfile.TemporaryDirectory() as tmp:
            verified=[]
            report=api.run(job,tmp,reference=reference,chunk_size=1,progress=None,
                           verify_inputs=lambda:verified.append(True))
            self.assertEqual(report["status"],"COMMON_EXACT_COEFFICIENT_REGRESSION_PASS")
            self.assertEqual((report["exact_matches"],report["reference_matches"],report["nonzero_count"]),(2,2,1))
            self.assertEqual(report["coefficients"][0]["rational"],reference[0]["rational"])
            self.assertFalse(report["coefficients"][1]["nonzero"])
            self.assertEqual(len(verified),1)
            logs=[]
            repeat=api.run(job,tmp,reference=reference,chunk_size=1,progress=logs.append)
            self.assertEqual(report,repeat)
            self.assertTrue(any('"resumed": true' in x for x in logs))
            self.assertEqual(len(list(Path(tmp).rglob("coefficient_report.json"))),1)

    def test_distinct_diagram_same_family_separate_results(self):
        job=self.fixture()
        other=dataclasses.replace(job,diagram="T02",raw={**job.raw, next(iter(job.raw)):((sp.Integer(1),1),)})
        with tempfile.TemporaryDirectory() as tmp:
            a=api.run(job,tmp,progress=None)
            b=api.run(other,tmp,progress=None)
            self.assertNotEqual(a["fingerprint"],b["fingerprint"])
            self.assertNotEqual(a["coefficients"][0]["rational"],b["coefficients"][0]["rational"])
            self.assertFalse(a["registry_promoted"])
            self.assertEqual(a["status"],"COMMON_EXACT_COEFFICIENT_AUDITED_PENDING_ARCHIVE")

    def test_invalid_graph_and_symbols_fail(self):
        j=self.fixture()
        with self.assertRaises(ValueError):
            api.validate_job(dataclasses.replace(j,zeros=frozenset((j.masters[0],))))
        with self.assertRaises(ValueError):
            api.validate_job(dataclasses.replace(j,expected_targets=frozenset()))
        with self.assertRaises(ValueError):
            api.validate_job(dataclasses.replace(j,raw={**j.raw,next(iter(j.raw)):((sp.Symbol("unknown"),1),)}))
        with self.assertRaises(ValueError):
            api.validate_job(dataclasses.replace(j,raw={**j.raw,next(iter(j.raw)):(("d",1),)}))

    def test_independent_identity_rejects_modular_alias(self):
        j=self.fixture()
        f=api.ExactField(j.symbols,j.points)
        d=sp.Symbol("d")
        value=f.exact(sp.prod(d-p[1] for p in j.points))
        f.check(value,[0,0,0])
        with self.assertRaises(ValueError):
            api.clear_and_compare(f,[],value)

    def test_no_terminal_on_failed_input_recheck(self):
        j=self.fixture()
        with tempfile.TemporaryDirectory() as tmp:
            def fail():
                raise ValueError("input changed")
            with self.assertRaises(ValueError):
                api.run(j,tmp,progress=None,verify_inputs=fail)
            self.assertEqual(list(Path(tmp).rglob("coefficient_report.json")),[])


if __name__=="__main__":
    unittest.main()
