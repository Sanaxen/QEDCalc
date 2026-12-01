"""Read-only evidence check and explicit deferral of an existing closure mismatch."""
import argparse
from examples import three_loop_master_basis_batch_controller as c
from three_loop.master_basis_api import build_family_spec

def main():
    p=argparse.ArgumentParser()
    p.add_argument("family");p.add_argument("envelope")
    p.add_argument("max_families",type=int)
    a=p.parse_args()
    if a.max_families<1:raise ValueError("Invalid family limit")
    with c._controller_lock():
        baseline=build_family_spec(a.family).baseline_seed.tag
        path=c.AUDIT_DIR/f"three_loop_{a.family.lower()}_masters_{baseline}_candidate_{a.envelope}_closure_audit.json"
        c.validate_closure_mismatch(a.family,baseline,path)
        c._change_deferral(a.family,"verified completed closure mismatch: "+str(path)+"; sha256="+c.hashlib.sha256(path.read_bytes()).hexdigest())
        return c.run_batch(None,a.max_families,resume_mode=True)
if __name__=="__main__":raise SystemExit(main())
