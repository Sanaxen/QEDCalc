"""Isolated s4d0-first continuation from the audited Shell05 s3d0 state."""
import argparse
from examples import three_loop_stage5_vp05_parent204_shell05 as base
ROOT=base.c.ROOT/"output"/"vp05_stage5_parent204_shell06"
AUDIT_SHA="ddce021a11d4e6a5741972db9a3b97586c8fd65d0af3b76798a7d84894701dc1"
PARTIAL_SHA="6e08450fa0fb9214fc1777f8b83199ec2e0c2b52ded78c7ec38d8aa0dcd348b3"
CHECKPOINT_SHA="ac9a8b1d3ee9b59c703994a3fdb372a3d3d28519c0fd6a1b733df63af8c3cb56"
DEFAULT_OPS=300000000
DEFAULT_TERMS=1000000

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--hours",type=float,default=2)
    ap.add_argument("--max-ops",type=int,default=DEFAULT_OPS)
    ap.add_argument("--max-terms",type=int,default=DEFAULT_TERMS)
    args=ap.parse_args()
    if not base.p.MAX_TERMS<=args.max_terms<=base.HARD_MAX_TERMS:ap.error("Pivot term budget")
    if not 0<args.hours<=12:ap.error("Budget <=12 hours")
    if not base.p.MAX_OPS<=args.max_ops<=base.HARD_MAX_OPS:ap.error("Operation budget")
    with base.c._controller_lock():
        base.c._cache_registry_once()
        base.v.require(set(base.c.execution_families())==set(base.c._load_deferred()["active"])=={base.s.stop.F},"Registry scope")
        pins={str(base.ROOT/"audit_s3d0.json"):AUDIT_SHA,str(base.ROOT/"s3d1_00112.json"):PARTIAL_SHA,str(ROOT/"s4d0_00144.json"):CHECKPOINT_SHA}
        base.r.check_pins(pins)
        try:
            base.run(args.hours,args.max_ops,continuation={"root":ROOT,"audit_sha":AUDIT_SHA,"checkpoint_sha":CHECKPOINT_SHA,"max_terms":args.max_terms,"telemetry":True})
        finally:
            base.r.check_pins(pins)
if __name__=="__main__":main()
