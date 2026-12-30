import unittest
import copy
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from examples.three_loop_stage5_legacy_evidence_review import Evidence
from examples.three_loop_stage5_inventory_full_master_plan import load_plan
from examples.three_loop_stage5_inventory_full_master_plan import SETTINGS,candidate

def fixture():
    rows=[]
    for short,(old,n,count,seed) in SETTINGS.items():
        family=short+"_full"
        base=[family+"["+str(i)+"]" for i in range(old)]
        extra=[family+"["+str(i)+"]" for i in range(old,n)]
        raw={"count":n,"missing":[],"extra":extra}
        final={"count":old,"exact_set_match":True}
        b={"files":{"masters":raw,"masters.final":final},"raw_alias_conflict":False,
           "raw_final_comparable":True,"raw_outside_registered":extra,"raw_only_vs_final":extra,
           "raw_outside_registered_and_mandatory":extra,"mandatory_count":count}
        rows.append({"family":family,"basis_id":short+"_final"+str(old),"registered_count":old,
                     "status":"RAW_SET_REVIEW_REQUIRED","errors":[],"sources":[{"masters":base}],
                     "proofs":["ready","proof"],"bound_results":[copy.deepcopy(b) for _ in range(3)]})
    rows.extend({"family":"other"+str(i),"status":"OTHER"} for i in range(40))
    return {"status":"REGISTRY_MASTER_INVENTORY_NOT_PROMOTION","registered_families":45,
            "registered_diagrams":72,"registry_mutated":False,"solver_executed":False,"families":rows}

class InventoryPlanTests(unittest.TestCase):
    def test_all_five(self):
        r=fixture()
        for short,(old,n,*_) in SETTINGS.items():
            _,a,b=candidate(r,short);self.assertEqual((len(a),len(b)),(old,n))
    def test_missing_mandatory(self):
        r=fixture();r["families"][0]["bound_results"][0]["raw_outside_registered_and_mandatory"]=[]
        with self.assertRaises(ValueError):candidate(r,"Q12")
    def test_different_axis(self):
        r=fixture();b=r["families"][0]["bound_results"][1];extra=b["files"]["masters"]["extra"]
        extra[-1]="different"
        for k in ("raw_outside_registered","raw_only_vs_final","raw_outside_registered_and_mandatory"):b[k]=extra
        with self.assertRaises(ValueError):candidate(r,"Q12")
    def test_new_unreviewed_family(self):
        r=fixture();r["families"][-1]["status"]="RAW_SET_REVIEW_REQUIRED"
        with self.assertRaises(ValueError):candidate(r,"Q12")
    def test_actual_files_and_union_scope(self):
        with TemporaryDirectory() as tmp:
            e=Evidence(Path(tmp));e.audit.mkdir(parents=True)
            record=fixture();row=record["families"][0];family="Q12_full"
            values=[family+"["+",".join(map(str,x+(0,0,0,0,0)))+"]"
                    for x in itertools.product((0,1),repeat=7) if any(x)]
            old=values[:24];raw=values[:63];targets=values[:85];union=values[:86]
            # Each list is exact, and the earlier union contains one integral
            # not included in the archived one-axis closure selection.
            def write(path,content):
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(content,encoding="utf-8")
                return path
            def lst(path,items):return write(path,"\n".join(items)+"\n")
            src=lst(e.audit/"source.txt",old)
            unionpath=lst(e.audit/"union.txt",union)
            ready=e.audit/"ready.json";proof=e.audit/"proof.json";union_audit=e.audit/"union_audit.json"
            row["proofs"]=[str(ready),str(proof)]
            row["sources"]=[{"masters":old}]
            boundaries=[]
            for b,seed in zip(row["bound_results"],("r9s3d2","r8s4d2","r8s3d3")):
                proj=e.output/("kira_q12_full_firefly_candidate_closure_r8s3d0_"+seed)
                result=proj/"results"/family
                b["result"]=str(result)
                extra=raw[24:];b["files"]["masters"]["extra"]=extra
                for key in ("raw_outside_registered","raw_only_vs_final","raw_outside_registered_and_mandatory"):
                    b[key]=extra
                lst(result/"masters",raw);lst(result/"masters.final",old)
                path=lst(proj/"mandatory_candidate_closure_targets.txt",targets)
                write(proj/"config/integralfamilies.yaml","same")
                write(proj/"config/kinematics.yaml","same")
                write(proj/"jobs.yaml",family+" select_mandatory_list "+path.name+
                      " run_firefly: true r: "+seed[1]+" s: "+seed[3]+" d: "+seed[5])
                log=write(proj/"run.log","Total time:")
                boundaries.append({"seed":seed,"project":str(proj),"stable":True,"kira_completed":True,
                                   "mandatory_file":str(path),"kira_log":str(log)})
            write(ready,json.dumps({"family":family,"proposed_master_basis_id":"Q12_final24",
                  "proof_audit":str(proof),"master_basis_source":str(src)}))
            write(union_audit,json.dumps({"family":family,"solver":"firefly","baseline_seed":"r8s3d0",
                  "required_envelope":"r8s3d2","audit_pass":True,"source_target_file":str(unionpath),
                  "candidate_masters":old,"mandatory_target_count":86}))
            write(proof,json.dumps({"family":family,"solver":"firefly","baseline_seed":"r8s3d0",
                  "candidate_envelope":"r8s3d2","audit_pass":True,"stable_under_one_axis_extensions":True,
                  "errors":[],"candidate_master_count":24,"candidate_master_file":str(src),
                  "boundary_rows":boundaries,"source_union_target_file":str(unionpath),"union_target_count":86,
                  "union_reduction_audit":str(union_audit)}))
            row["evidence_sha256"]={}
            spec=SimpleNamespace(family_id=family,master_basis_id="Q12_final24",top_sector=127)
            plan=load_plan(e,"Q12",record,spec)
            self.assertEqual((len(plan["preferred"]),len(plan["mandatory"]),len(plan["residual"])),(63,86,23))
            self.assertEqual(plan["historical_union_extra_count"],1)
            self.assertEqual(plan["solver"],"firefly")
if __name__=="__main__":unittest.main()
