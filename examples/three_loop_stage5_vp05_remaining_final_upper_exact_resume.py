"""Resume the unchanged upper exact proof with a scoped native memory budget.

The original proof file is intentionally unchanged: its SHA256 is part of
the existing source and exact-block checkpoint identities.
"""
import json
import time
from contextlib import contextmanager
from pathlib import Path

GIB=1024**3
OLD_CAP=2*GIB
UPPER_CAP=8*GIB
PROOF_HASHES={
    "3f8fc12369f5cc1e6d00e618926503af5ba97a74db9ba8a7c6233de533d4247d", # LF
    "c6351b7e3deee931ea0e2734d7458e1b3aefbba33b99199591ec5374941fa523", # CRLF
}

@contextmanager
def scoped_budget(guard,emit=print,clock=time.monotonic):
    """Raise only this process's cap; preserve host commit guard and restore."""
    old_cap=guard.PROCESS_CAP
    old_check=guard.check_host
    # nuisance_frontier re-exports dot_focus.check_host/enforce_host.
    # Assigning its PROCESS_CAP alone does not change the function globals.
    checker_globals=old_check.__globals__
    enforce=checker_globals.get("enforce_host")
    owner=getattr(enforce,"__globals__",None)
    if (owner is None or enforce is not guard.enforce_host
            or owner is not checker_globals or owner.get("check_host") is not old_check
            or owner.get("Cap") is not guard.Cap
            or old_cap!=OLD_CAP or owner.get("PROCESS_CAP")!=OLD_CAP
            or guard.COMMIT_RESERVE!=2*GIB or owner.get("COMMIT_RESERVE")!=2*GIB):
        raise RuntimeError("Unexpected original upper memory policy or guard binding")
    initial=old_check()
    if initial["system_commit_available_bytes"]<UPPER_CAP+guard.COMMIT_RESERVE:
        raise guard.Cap("upper_resume_initial_commit_headroom")
    emit("VP05_UPPER_RESUME_BUDGET "+json.dumps(dict(old_process_cap=old_cap,
        process_cap=UPPER_CAP,commit_reserve=guard.COMMIT_RESERVE,
        effective_cap_owner=owner.get("__name__"),
        initial=initial)),flush=True)
    last=[-float("inf")]
    def check():
        try:
            v=old_check()
        except guard.Cap as exc:
            emit("VP05_UPPER_RESUME_MEMORY_STOP "+json.dumps(dict(reason=str(exc),
                effective_process_cap=owner["PROCESS_CAP"],sample=guard.memory_sample())),flush=True)
            raise
        now=clock()
        if now-last[0]>=60:
            emit("VP05_UPPER_RESUME_MEMORY "+json.dumps(v),flush=True)
            last[0]=now
        return v
    try:
        owner["PROCESS_CAP"]=UPPER_CAP
        guard.PROCESS_CAP=UPPER_CAP
        guard.check_host=check
        # Exercise the real enforcer without consuming memory; a 3GiB
        # sample must pass, 8GiB must fail, and the host reserve must hold.
        sample=dict(initial,private_commit_bytes=3*GIB,working_set_bytes=3*GIB)
        enforce(sample)
        for probe,reason in (
            (dict(sample,private_commit_bytes=UPPER_CAP),"process_memory"),
            (dict(sample,system_commit_available_bytes=GIB),"host_commit_reserve")):
            try:enforce(probe)
            except guard.Cap as exc:
                if str(exc)!=reason:raise
            else:raise RuntimeError("Effective upper memory guard probe failed: "+reason)
        emit("VP05_UPPER_RESUME_EFFECTIVE_BUDGET "+json.dumps(dict(
            owner=owner.get("__name__"),process_cap=owner["PROCESS_CAP"],
            commit_reserve=owner["COMMIT_RESERVE"],guard_probes_pass=True)),flush=True)
        yield
    finally:
        guard.check_host=old_check
        guard.PROCESS_CAP=old_cap
        owner["PROCESS_CAP"]=OLD_CAP

def checkpoint_inventory(root):
    items=[]
    for path in sorted(root.glob("sector237_1_*_checkpoint.json")):
        st=json.loads(path.read_text(encoding="utf-8"))
        if st.get("done",0)>=350 and st.get("parts") and st.get("fingerprint"):
            items.append(dict(path=str(path),done=st["done"],parts=len(st["parts"]),fingerprint=st["fingerprint"]))
    if not items:raise RuntimeError("No completed upper checkpoint >=350; do not restart from scratch")
    return items

def main():
    from examples import three_loop_stage5_vp05_remaining_final_upper_exact as proof
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    if proof.file_hash(proof.__file__) not in PROOF_HASHES:
        raise RuntimeError("Original upper proof code hash differs; do not reuse checkpoints")
    items=checkpoint_inventory(Path("output/vp05_stage5_remaining_final_upper_exact"))
    print("VP05_UPPER_RESUME_CHECKPOINT_CANDIDATES "+json.dumps(items),flush=True)
    with scoped_budget(w.j):
        return proof.run()

if __name__=="__main__":main()
