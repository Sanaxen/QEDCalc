"""Verify the corrected executable registry and all committed master identities."""
import csv
import io
from pathlib import Path
from three_loop import master_basis_correction_policy as p

def csv_text(catalogue):
    buf=io.StringIO(newline="")
    out=csv.writer(buf,lineterminator="\n")
    out.writerow(["canonical_family","master_basis_id","master_number",*("a"+str(i) for i in range(1,13)),"integral"])
    from three_loop.master_basis_api import parse_integral
    for family,r in sorted(catalogue.items()):
        for i,k in enumerate(r["masters"],1):
            _,indices=parse_integral(k)
            out.writerow([family,r["basis_id"],i,*indices,k])
    return buf.getvalue()

def verify_index(path,catalogue):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    result={r["diagram"]:(r["canonical_family"],r["master_basis_id"],int(r["master_count"])) for r in rows}
    expected={d:(family,r["basis_id"],r["master_count"]) for family,r in catalogue.items() for d in r["diagram_ids"]}
    p.require(len(rows)==len(result)==72 and result==expected,"Committed 72-diagram index mismatch")

def main():
    from examples import three_loop_master_basis_batch_controller as c
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop import master_basis_api as api, vp03_operational_review_policy as vp03, vp05_registration_policy as vp05
    from three_loop.master_basis_batch import atomic_json
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    with c._controller_lock():
        no_wsl_solver_or_guard();c._cache_registry_once()
        _,a=api._global_registry();registry=a["canonical_registry"]
        schedule=build_master_basis_schedule(load_topologies())
        p.require(schedule["audit_pass"] and schedule["canonical_family_count"]==45
                  and schedule["master_basis_complete_family_count"]==45
                  and schedule["complete_diagram_coverage"]==72 and not schedule["schedule"]
                  and not schedule["open_mathematical_reviews"] and not c._load_deferred()["active"],
                  "Current registry schedule/ledger")
        p.require(registry[vp03.FAMILY]["master_basis_certification"]==vp03.metadata()
                  and registry[vp05.FAMILY]["master_basis_certification"]==vp05.metadata(),"VP policies changed")
        cat=p.verify_all(c.ROOT,registry)
        verify_index(c.ROOT/"doc/THREE_LOOP_MASTER_BASIS_REGISTER.csv",cat)
        # Do not overwrite any conflicting output. Catalogue and index in Git are authoritative.
        path=c.AUDIT_DIR/"three_loop_master_basis_registered_integrals.csv"
        blob=csv_text(cat).encode("utf-8-sig")
        if path.exists():p.require(path.read_bytes()==blob,"Existing integral index differs")
        else:
            with path.open("xb") as f:f.write(blob)
        p.require(path.read_bytes()==blob,"Integral index reread")
        for f,r in p.CORRECTIONS.items():
            print("MASTER_CORRECTION_REGISTERED",f,r["old_basis_id"],r["proposed_basis_id"],flush=True)
        payload={"status":"MASTER_CORRECTION_REGISTRATION_VERIFIED","families":45,"diagrams":72,
                 "deferred":0,"correction_count":9,"family_summed_master_count":3849,
                 "known_open_boundary_reviews":0,"preflight_sha256":p.PREFLIGHT_SHA,
                 "catalogue_sha256":p.CATALOG_SHA,"integral_csv_sha256":p.sha(path),
                 "diagram_index_sha256":p.sha(c.ROOT/"doc/THREE_LOOP_MASTER_BASIS_REGISTER.csv"),
                 "corrections":p.CORRECTED_IDS,"solver_executed":False,**p.LIMITATIONS}
        report=c.AUDIT_DIR/"three_loop_master_correction_registration_verified.json"
        if report.exists():p.require(p.read(report)==payload,"Existing registration receipt differs")
        else:atomic_json(report,payload)
        p.require(p.read(report)==payload,"Registration receipt reread")
        print("MASTER_CORRECTION_REGISTRATION_REPORT",str(report),flush=True)
        print("MASTER_CORRECTION_INTEGRAL_INDEX",str(path),flush=True)
        print("MASTER_CORRECTION_REGISTRATION_VERIFIED 9/9 corrections; 45/45 families; 72/72 diagrams; 3849 family-summed masters; 0 deferred; 0 known open boundary reviews",flush=True)
if __name__=="__main__":main()
