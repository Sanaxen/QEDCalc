"""Unified, read-only planning and sequential dispatch for exact coefficients.

The existing three computation modules remain unchanged. Native guards run their
own child; never wrap a WSL Kira supervisor inside the native kill-only guard.
No unreviewed gap job or completed diagram is executed automatically.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

from examples import three_loop_exact_coefficients as legacy
from examples import three_loop_direct_family_batch as direct
from examples import three_loop_family_gap_solve as gap

inv, core, require = legacy.inv, legacy.core, legacy.require
ROOT=inv.ROOT
LEGACY_READY={"READY_PREFLIGHT_ONLY","READY_REGRESSION_PREFLIGHT_ONLY"}
DIRECT_READY={"READY_TO_PREPARE","READY_TO_RESUME_PROJECTION","READY_TO_REVIEW_REDUCTIONS"}
GAP_READY={"READY_APPROVED_FAMILY_GAP","READY_AUDIT_SOLVED_GAP"}
READY=LEGACY_READY|DIRECT_READY|GAP_READY
DONE="ALREADY_REGISTERED"
ERRORS=(OSError,ValueError,RuntimeError,KeyError,TypeError,StopIteration)


def projected_registry(root):
    idx=inv.read_json(root/direct.pa.REGISTRY)
    rows={e["diagram"]:e for e in idx["entries"]}
    require(idx["catalogue_sha256"]==inv.CATALOGUE_SHA and idx["definitions_sha256"]==inv.DEFINITIONS_SHA
            and idx["diagram_count"]==len(inv.EXPECTED_IDS)
            and len(rows)==len(idx["entries"])==idx["registered_diagrams"],"invalid projected registry")
    return rows


def inspect_direct(root,g,entry):
    """Read just current source/checkpoint bindings; never generate a projection."""
    sig=direct.context(root,g)[0];fp=core.digest(sig)
    parent=root/"output/three_loop_coefficient_prepare"/g;out=parent/fp
    sc,cp,rp=(out/n for n in ("scalar_projection.json","canonical_projection.json","prepare_report.json"))
    meta={"preparation_fingerprint":fp,"projection_registered":entry is not None,
          "checkpoint":out.relative_to(root).as_posix()}
    if entry is not None:
        path=direct.pa.REGISTRY.parent/(g+".json")
        raw=inv.read_bytes(root/path);a=json.loads(raw)
        require(inv.sha(raw)==next(x["sha256"] for x in entry["files"] if x["path"]==path.as_posix())
                and entry["status"]==a["status"]=="REGISTERED_EXACT_PROJECTED_AMPLITUDE"
                and a["registry_promoted"] is True and a["diagram"]==g
                and a["basis"]==sig["basis"] and a["provenance"]["preparation_fingerprint"]==fp,
                "registered projection or preparation signature differs")
        for rec in a["sources"]:
            if rec["path"].startswith("output/"):
                require(inv.sha(inv.read_bytes(root/rec["path"]))==rec["sha256"],
                        "registered projection source missing or changed")
        require(all(p.is_file() for p in (sc,cp,rp)),"registered preparation missing")
    if not sc.is_file():
        # Never silently repeat a long trace after changing the environment.
        require(not any(parent.glob("*/scalar_projection.json")) and not cp.exists() and not rp.exists(),
                "existing projection at another fingerprint or incomplete source; review required")
        return {"status":"READY_TO_PREPARE",**meta},None
    s=inv.read_json(sc)
    require(s["diagram"]==g and s["fingerprint"]==fp and core.digest(s["rows"])==s["rows_sha256"]
            and bool(s["rows"]),"scalar checkpoint binding differs")
    if not (cp.is_file() and rp.is_file()):
        return {"status":"READY_TO_RESUME_PROJECTION",**meta},None
    c,r=inv.read_json(cp),inv.read_json(rp)
    require(c["diagram"]==r["diagram"]==g and c["fingerprint"]==r["fingerprint"]==fp
            and r["signature"]==sig and c["family"]==sig["basis"]["family"]
            and core.digest(c["rows"])==c["rows_sha256"]
            and inv.sha(inv.read_bytes(sc))==c["scalar_sha256"]==r["scalar_projection_sha256"]
            and inv.sha(inv.read_bytes(cp))==r["canonical_projection_sha256"]
            and r["status"]=="DIRECT_FAMILY_DEMAND_READY","canonical checkpoint binding differs")
    targets={inv.tuple12(x["indices"]) for x in c["rows"]}
    require(len(targets)==len(c["rows"])==r["canonical_target_count"] and targets,"invalid canonical demand")
    return {"status":"READY_TO_REVIEW_REDUCTIONS","target_count":len(targets),**meta},targets


def pending_review(root,family,targets):
    """Recognize a prior gap report as a scheduling hint, not solver approval.

    The old review format does not pin every projection fingerprint. A matching
    scope and demand counts may indicate review pending; explicit refresh
    rechecks actual FORM sources. This never authorizes a calculation.
    """
    if not targets or any(v is None for v in targets.values()):
        return None
    union=set().union(*targets.values())
    for p in sorted((root/gap.reuse.OUT/family).glob("review_*.json")):
        try:
            r=inv.read_json(p);cov=r["coverage"]
            if not (p.stem=="review_"+core.digest(r) and r["family"]==family
                    and r["status"]=="SAVED_FORM_CLOSURE_GAPS" and r["diagrams"]==sorted(targets)
                    and cov["target_count"]==len(union) and cov["closure"] is False
                    and set(map(tuple,cov["unresolved_targets"]))<=union
                    and all(r["individual_coverage"][g]["target_count"]==len(v)
                            and set(map(tuple,r["individual_coverage"][g]["unresolved_targets"]))<=v
                            for g,v in targets.items())):
                continue
            return p.relative_to(root).as_posix()
        except ERRORS:
            continue
    return None


def approved_state(root,family):
    """Use the same read-only byte preflight the real guarded solver uses."""
    project,*_=gap.preflight(root,family)
    rc=project/gap.guard.RECEIPT
    if rc.exists():
        r=inv.read_json(rc)
        require(r["success"] is True and r["reason"]=="kira_exit" and r["kira_returncode"]==0,
                "unsuccessful solver receipt; preserve state for review")
        require(not (project/gap.guard.LOCK).exists(),"solver lock still present")
        return "READY_AUDIT_SOLVED_GAP"
    protected=(gap.guard.STOP,gap.guard.LOCK,gap.guard.LOG,"exact_kira_metrics.jsonl",
               "results","tmp","sectormappings","pyred","firefly_saves","ff_save","firefly_saves_alt")
    require(not any((project/n).exists() for n in protected),"unfinished solver state; preserve for review")
    return "READY_APPROVED_FAMILY_GAP"


def plan(root,diagram=None,family=None,regression=False):
    require(not (diagram and family),"choose diagram or family")
    rows=legacy.plan(root,diagram,regression)
    if family:
        rows=[r for r in rows if r["family"]==family]
        require(bool(rows),"unknown family")
    a=projected_registry(root);by_family={};targets={}
    for r in rows:
        g=r["diagram"];f=r["family"]
        r.update(route="none",synthesis_ready=False,projection_registered=g in a)
        if r["status"]==DONE:continue
        if g in direct.PROFILES and not regression:
            r["route"]="direct"
            try:
                state,keys=inspect_direct(root,g,a.get(g))
                r.update(state);targets[g]=keys
            except ERRORS as exc:
                r.update(status="BLOCKED_PROJECTION_REVIEW",detail=str(exc))
            by_family.setdefault(f,[]).append(r)
        elif g in legacy.ADAPTERS:
            r["route"]="legacy";r["synthesis_ready"]=r["status"] in LEGACY_READY
    for f,group in by_family.items():
        if f in gap.APPROVED:
            if not all(r["status"] in DIRECT_READY for r in group):
                for r in group:
                    if r["status"] in DIRECT_READY:
                        r.update(status="BLOCKED_FAMILY_MEMBER",detail="family projection review required")
                continue
            # Approved scope is fixed across individual and family requests.
            # No bypass of the full approved source/target evidence.
            try:
                status=approved_state(root,f)
                for r in group:r.update(status=status,route="gap",detail=None)
            except ERRORS as exc:
                for r in group:r.update(status="BLOCKED_APPROVED_GAP_PREFLIGHT",detail=str(exc))
        elif all(r["status"] in DIRECT_READY for r in group):
            pending=pending_review(root,f,{r["diagram"]:targets.get(r["diagram"]) for r in group})
            if pending:
                for r in group:r.update(status="BLOCKED_GAP_REVIEW_REQUIRED",gap_review=pending)
    return rows


def launch(root,module,args,*,guarded=False,hours=None):
    cmd=[sys.executable,"-u","-m","examples."+module,*args]
    if guarded:cmd.append("--guard")
    if hours is not None:cmd.extend(["--hours",str(hours)])
    print("COEFFICIENT_PIPELINE_DISPATCH",json.dumps({"module":module,"args":args,"guarded":guarded,"hours":hours}),flush=True)
    return subprocess.call(cmd,cwd=root)


def execute(root,rows,*,diagram=None,all_ready=False,regression=False,hours=None,refresh_review=False):
    """Sequential runs; a newly found gap pauses that family, fatal error stops."""
    if refresh_review:
        require(not all_ready,"refresh review requires explicit diagram/family")
    pending=[r for r in rows if r["status"]!=DONE]
    done=set();outcomes=[];exit_code=0
    for r in pending:
        g,f,status,route=(r[k] for k in ("diagram","family","status","route"))
        if g in done:continue
        allowed=status in READY or (refresh_review and status=="BLOCKED_GAP_REVIEW_REQUIRED")
        if not allowed:
            outcomes.append({"diagram":g,"status":status,"executed":False});continue
        group=[r]
        # Family mode or all-ready: one direct-family call, never a second
        # execution of the partner. Single diagram requests remain single.
        if not diagram and route in ("direct","gap") and f in direct.FAMILY_GROUPS:
            group=[x for x in pending if x["family"]==f and x["route"] in ("direct","gap")]
            if any(x["status"] not in READY and not (refresh_review and x["status"]=="BLOCKED_GAP_REVIEW_REQUIRED") for x in group):
                outcomes.append({"family":f,"status":"BLOCKED_FAMILY_MEMBER","executed":False})
                done.update(x["diagram"] for x in group);continue
            require(all(x["route"]==route for x in group),"mixed family dispatch")
        done.update(x["diagram"] for x in group)
        selector=["--diagram",g] if diagram or f not in direct.FAMILY_GROUPS else ["--family",f]
        if route=="legacy":
            code=launch(root,"three_loop_exact_coefficients",["--diagram",g]+(["--regression"] if regression else []),guarded=True,hours=hours)
        elif route=="gap":
            # The approved Kira job is family-wide; explicit single-figure
            # selection solves the shared gap but synthesizes only that figure.
            code=launch(root,"three_loop_family_gap_solve",["--family",f]+(["--solve-only"] if diagram else []),hours=hours)
            if code==0 and diagram:
                code=launch(root,"three_loop_direct_family_batch",selector,guarded=True,hours=hours)
        else:
            code=launch(root,"three_loop_direct_family_batch",selector,guarded=True,hours=hours)
        outcomes.append({"diagrams":[x["diagram"] for x in group],"route":route,"exit_code":code,"executed":True})
        if code not in (0,2):
            exit_code=code;break
        if code==2:exit_code=2
    if not all_ready and pending and (not outcomes or any(not o["executed"] for o in outcomes)):
        exit_code=exit_code or 2
    print("COEFFICIENT_PIPELINE_RESULT",json.dumps({"outcomes":outcomes,"exit_code":exit_code}),flush=True)
    return exit_code


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument("--diagram",choices=inv.EXPECTED_IDS)
    group.add_argument("--family")
    group.add_argument("--all-ready",action="store_true")
    group.add_argument("--archive-report",type=Path)
    p.add_argument("--report-sha256")
    p.add_argument("--plan-only",action="store_true")
    p.add_argument("--regression",action="store_true")
    p.add_argument("--refresh-review",action="store_true")
    p.add_argument("--hours",type=int,choices=(2,12,24))
    return p


def main(root,args):
    if args.archive_report:
        require(args.report_sha256 and not (args.regression or args.plan_only or args.refresh_review),
                "archive-only requires report hash and no plan/regression/refresh")
        return launch(root,"three_loop_exact_coefficients",
                      ["--archive-report",str(args.archive_report),"--report-sha256",args.report_sha256],guarded=True,hours=args.hours)
    require(args.report_sha256 is None,"report hash requires --archive-report")
    require(not args.refresh_review or args.diagram or args.family,"refresh requires explicit selection")
    require(not args.regression or args.diagram or args.all_ready,"regression requires diagram or all-ready")
    rows=plan(root,args.diagram,args.family,args.regression)
    print("COEFFICIENT_PIPELINE_PLAN",json.dumps({"counts":dict(Counter(r["status"] for r in rows)),
           "diagram_count":len(rows),"coefficient_slots":sum(r["slots"] for r in rows),"rows":rows},ensure_ascii=False),flush=True)
    if args.plan_only or not (args.diagram or args.family or args.all_ready):return 0
    return execute(root,rows,diagram=args.diagram,all_ready=args.all_ready,regression=args.regression,
                   hours=args.hours,refresh_review=args.refresh_review)


if __name__=="__main__":
    sys.exit(main(ROOT,parser().parse_args()))
