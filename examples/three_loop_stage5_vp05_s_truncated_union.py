"""Actual guarded Kira 3 truncated-seed union trial; not standard S retention."""
import argparse
import collections
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from examples.three_loop_stage5_vp05_s_local_candidate_check import (
    ROOT, MANIFEST, MANIFEST_SHA, INPUTS, fmt, digest, read, keys, sector,
    require, no_wsl_solver_or_guard, ordinary_path)
from examples import three_loop_stage5_vp05_closure_target_linkage as link

F="VP05_full"
STATUS="VP05_S_TRUNCATED_UNION_NOT_STANDARD_RETENTION"
PROJECT=ROOT/"kira_vp05_full_stage5_truncated_union_r8s6d2_l4"
LOG="vp05_s_truncated_union.log"
REFINED_PROJECT=ROOT/"kira_vp05_full_stage5_truncated_union_r8s6d2_l4_refine1"
WIDER_PROJECT=ROOT/"kira_vp05_full_stage5_truncated_union_r8s6d2_l2"
REFINED_REPORT=ROOT/"vp05_stage5_s_truncated_union"/"report_1798594108813165800.json"
REFINED_REPORT_SHA="fd2886b79d84aa02ff2fee3b55a8f859056e6b66407da8b2847011db32efe9f8"
REFINED_MASTER_SHA="788b88f3dc9dc4a945c3c0dd05434e0f41948748111bae677f20a6524fa40ae3"
REFINED_GUARD_SHA="5d29268a3c92f77c1bbc4c09cb505c2f9b8ca5b8269a1fcdc4d2a1d43384226d"
REFINED_LOG_SHA="5530c0c8548234fecfa00e676c231449a3a47226558e2af23752f6df93bdbfdc"
PRIOR_REPORT=ROOT/"vp05_stage5_s_truncated_union"/"report_1798593306584253400.json"
PRIOR_MASTER_SHA="1c9a1809443a95a07ffa73d51b6cbe88731ccd0a2688d24f13ca3292d228dd91"
PRIOR_GUARD_SHA="ba261ac5c8f5317868987f48de90468ab73518c71823e58b23d82ccef4ae8e75"
PRIOR_LOG_SHA="f369397e9a8b0fb486ffc40d3fe03fba77f14a354239c46490f362a8064d726a"
PRIOR_EXTRA_COUNTS={90:32,116:4,154:47,170:4,178:38,180:34,186:1,198:27,210:8,
                    214:107,218:339,234:1,244:224,248:43}
PRE=ROOT/"vp05_stage5_global_closure_preaudit"/"report_1798584326775139900.json"
ANCESTRY=ROOT/"vp05_stage5_global_closure_ancestry"/"report_1798584888724075900.json"
DUAL=ROOT/"vp05_stage5_s_parametric_dual"/"report_1798592576485846800.json"
PINS={
    PRE:"1f2751947bb36a46a18e9f1a05ea03bc749257e6e789e5c344e2e3dcc9cc0f88",
    ANCESTRY:"7c85a69dcc8133ebd5123af69c8c51b80645130770b5571529eafe7450a09fa9",
    DUAL:"da0e2e84166aa319e7c8e76d279873f0cff9f7ed097dfd5081f8f732a43354bc",
    MANIFEST:MANIFEST_SHA}
SOURCES=[
    ("vp05_stage5_remaining_generic_exact_blocks/report_1798529265409300700.json",
     "22d71cd6bd474f85b903638a5c87deb827ecf86d9cf63b63c9b051bd8b24ceef",6218,6178,1031,[8,3,4]),
    ("vp05_stage5_remaining_generic_exact_blocks/report_1798531030401395500.json",
     "507e3fad6e262bcfd139f7663b19d7ffce4578f0d112df651f01a9dd760d4761",10304,10247,387,[8,5,3]),
    ("vp05_stage5_remaining_final_upper_exact/report_1798580491031528800.json",
     "6111edab1b6301f9e1c6bfc8a3d207f124ce81b4b718b207c189cfc9423e8177",21736,21736,687,[8,4,3])]
INPUT_RECEIPT="truncated_union_input_receipt.json"

def rsd(k):
    return (sum(max(0,v) for v in k),sum(max(0,-v) for v in k),
            sum(max(0,v-1) for v in k))

def source_list(f):
    # Huge coefficient weights follow sources. Read only a bounded prefix.
    b=bytearray()
    for _ in range(64):
        chunk=f.read(1024*1024)
        b.extend(chunk)
        m=re.search(rb'"sources"\s*:\s*\[',b)
        if m:
            try:
                value,_=json.JSONDecoder().raw_decode(bytes(b[m.end()-1:]).decode("utf-8",errors="replace"))
                require(isinstance(value,list),"Source list")
                return value
            except json.JSONDecodeError:
                pass
        if not chunk:break
    raise RuntimeError("Source list not found within 64 MiB")

def inventory(rows):
    require(len({x["index"] for x in rows})==len(rows) and all(type(x["index"]) is int and x["index"]>=0 for x in rows),"Selected source indices")
    counts=collections.Counter();outside=0;maxima=[0,0,0]
    for row in rows:
        ref=row["reference"];kind=ref["kind"];counts[kind]+=1
        if kind not in ("ibp","raw_ibp"):continue
        k=link.key(ref["seed"]);a,b=ref["derivative"]
        require(type(a) is int and type(b) is int and 0<=a<3 and 0<=b<5,"Derivative")
        v=rsd(k)
        outside+=not all(x<=y for x,y in zip(v,(8,6,2)))
        maxima=[max(x,y) for x,y in zip(maxima,v)]
    return {"selected":len(rows),"kinds":dict(counts),"raw":counts["ibp"]+counts["raw_ibp"],
            "outside_r8s6d2":outside,"max_rsd":maxima}

def plan(targets,masters,refinement=None,l=4):
    require(type(l) is int and 0<=l<=4,"Truncation parameter")
    require(len(targets)==530 and len(masters)==63 and masters<=targets,"Union scope")
    overrides={255:6}
    for k in targets:
        r,s,d=rsd(k);sec=sector(k)
        require(0<sec<=255 and r<=8 and s<=6 and d<=2,"Target outside envelope")
        if s>max(1,sec.bit_count()-4+1):
            overrides[sec]=max(overrides.get(sec,0),s)
    for sec,s in (refinement or {}).items():
        require(type(sec) is int and 0<sec<=255 and type(s) is int and 1<=s<=6,"Refinement cap")
        overrides[sec]=max(overrides.get(sec,0),s)
    def cap(sec):return min(6,max(1,sec.bit_count()-l+1,overrides.get(sec,0)))
    require(all(rsd(k)[1]<=cap(sector(k)) for k in targets),"Truncation removed mandatory seed")
    def estimate(truncated):
        total=0
        for sec in range(1,256):
            t=sec.bit_count();s=cap(sec) if truncated else 6
            total+=sum(math.comb(d+t-1,t-1) for d in range(min(2,8-t)+1))*math.comb(12-t+s,12-t)
        return total
    return {"seed":[8,6,2],"l":l,"explicit_s_caps":{str(s):v for s,v in sorted(overrides.items())},
            "mandatory":[fmt(k) for k in sorted(targets)],"preferred":[fmt(k) for k in sorted(masters)],
            "untruncated_seed_estimate":estimate(False),"truncated_seed_estimate":estimate(True)}

def refinement_caps(item,extras):
    previous={int(sec):s for sec,s in item["explicit_s_caps"].items()}
    out={}
    for k in extras:
        sec=sector(k);r,s,d=rsd(k)
        require(0<sec<=255 and r<=8 and s<=6 and d<=2,"Extra outside seed envelope")
        old=max(1,sec.bit_count()-item["l"]+1,previous.get(sec,0))
        # One additional numerator shell beyond the observed extra, and
        # at least one beyond the previous cap, without exceeding standard s=6.
        out[sec]=max(out.get(sec,0),min(6,max(old+1,s+1)))
    return out

def verified_refinement(item,detail):
    require(detail["actual_count"]==972 and detail["exact_set_match"] is False
            and not detail["missing"] and detail["master_sha256"]==PRIOR_MASTER_SHA
            and detail["guard_sha256"]==PRIOR_GUARD_SHA
            and detail["log_sha256"]==PRIOR_LOG_SHA,"Prior Kira output mismatch")
    extras=keys(detail["extra"])
    require(len(extras)==909 and collections.Counter(sector(k) for k in extras)==PRIOR_EXTRA_COUNTS,
            "Prior extra inventory mismatch")
    return refinement_caps(item,extras)

def verify_refined_match(item,detail):
    require(item["l"]==4 and item["truncated_seed_estimate"]==310664
            and len(item["mandatory"])==530 and len(item["preferred"])==63,"Refined plan scope")
    require(detail["actual_count"]==63 and detail["exact_set_match"] is True
            and detail["extra"]==detail["missing"]==[]
            and detail["master_sha256"]==REFINED_MASTER_SHA
            and detail["guard_sha256"]==REFINED_GUARD_SHA
            and detail["log_sha256"]==REFINED_LOG_SHA,"Refined master match receipt")

def wider_plan(item,targets,masters):
    caps={int(sec):v for sec,v in item["explicit_s_caps"].items()}
    wider=plan(targets,masters,caps,l=2)
    require(wider["mandatory"]==item["mandatory"] and wider["preferred"]==item["preferred"]
            and wider["explicit_s_caps"]==item["explicit_s_caps"]
            and wider["seed"]==item["seed"] and wider["l"]<item["l"],"Nested seed input mismatch")
    def cap(sec,p):
        return min(6,max(1,sec.bit_count()-p["l"]+1,p["explicit_s_caps"].get(str(sec),0)))
    increases=[sec for sec in range(1,256) if cap(sec,wider)>cap(sec,item)]
    require(all(cap(sec,wider)>=cap(sec,item) for sec in range(1,256))
            and bool(increases) and wider["truncated_seed_estimate"]>item["truncated_seed_estimate"],"Non-nested seed")
    return wider,increases

def render_jobs(item):
    lines=["jobs:","  - reduce_sectors:","      reduce:"]
    # Explicit s caps protect mandatory integrals in lower sectors.
    for sec,s in sorted(item["explicit_s_caps"].items(),key=lambda x:-int(x[0])):
        lines.append(f"        - {{topologies: [{F}], sectors: [{sec}], r: 8, s: {s}, d: 2}}")
    lines+=["      truncate_sp:",f"        - {{topologies: [{F}], l: {item['l']}}}",
            "      select_integrals:","        select_mandatory_list:",f"          - [{F},mandatory.txt]",
            '      preferred_masters: "preferred.txt"',"      run_symmetries: true","      run_initiate: true",
            "      run_triangular: false","      run_back_substitution: false","      run_firefly: false"]
    return "\n".join(lines)+"\n"

def state(project,item,api):
    if not project.exists():return "NEW",None
    ordinary_path(project)
    require(project.is_dir(),"Project directory")
    rec=read(project/INPUT_RECEIPT)
    require(rec["plan"]==item and set(rec["inputs"])==set(INPUTS),"Input receipt scope")
    for f,h in rec["inputs"].items():
        ordinary_path(project/f);require(digest(project/f)==h,"Changed input "+f)
    require((project/"jobs.yaml").read_text(encoding="utf-8")==render_jobs(item),"Job contents")
    for f,k in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
        require((project/f).read_text(encoding="utf-8").splitlines()==item[k],"Target list changed "+f)
    require(not (project/"standard_guard_running.lock").exists(),"Active guard")
    receipt=project/"standard_guard_exit.json"
    if not receipt.exists():
        files={x.relative_to(project).as_posix() for x in project.rglob("*") if x.is_file()}
        require(files==set(INPUTS)|{INPUT_RECEIPT},"Preserve incomplete project")
        return "PREPARED",None
    q=read(receipt)
    detail={"guard":q,"guard_sha256":digest(receipt)}
    if q.get("success") is not True:return "STOPPED",detail
    require(q.get("reason")=="kira_exit" and q.get("kira_returncode")==0 and q.get("mirror_failures")==0,"Guard completion")
    require("Total time:" in (project/LOG).read_text(encoding="utf-8",errors="replace"),"Missing completion")
    path,actual=api.find_master_list(project,F)
    got=keys(actual);expected=keys(item["preferred"])
    detail.update(actual_count=len(got),exact_set_match=got==expected,missing=[fmt(k) for k in sorted(expected-got)],
                  extra=[fmt(k) for k in sorted(got-expected)],master_source=str(path),
                  master_sha256=link.sha(path),log_sha256=link.sha(project/LOG))
    return "COMPLETED",detail

def run(args):
    from examples import three_loop_stage5_vp05_203_conditional_angular as g
    from examples import three_loop_master_basis_batch_controller as c
    from examples import three_loop_master_basis_candidate_closure as cc
    from three_loop import master_basis_api as api
    from three_loop.master_basis_batch import atomic_json
    started=time.monotonic();g.j.check_host()
    pins={};data={p:read(link.bind(pins,p,h)) for p,h in PINS.items()}
    p=data[PRE];a=data[ANCESTRY];du=data[DUAL];m=data[MANIFEST]
    require(p["mandatory_covered"]==78 and p["union_target_count"]==530 and p["formal_s_retention"]==0
            and a["historical_union_refinement_chain_consistent"] and a["r_historical_set_match"]
            and a["d_guarded_isolated_set_match"] and du["formal_sector_local_dual_rank"]==46
            and all(x["full_closure_proven"] is False for x in (p,a,du)),"Prior evidence scope")
    targets=keys([x["target"] for x in p["targets"]]);masters=keys(m["candidate_masters"])
    require(masters==keys(m["closure_targets"]),"Manifest scope")
    union=link.bind(pins,Path(m["source_union_target_file"]))
    require(targets==keys(cc._read_integrals(union,F)),"Original union target set")
    require(a["evidence"].get(str(union))==pins[str(union)],"Original union pin")
    audits=[]
    for name,h,n,raw,out,maxima in SOURCES:
        path=link.bind(pins,ROOT/name,h)
        with path.open("rb") as f:inv=inventory(source_list(f))
        require((inv["selected"],inv["raw"],inv["outside_r8s6d2"],inv["max_rsd"])==(n,raw,out,maxima),"Source envelope mismatch")
        audits.append(dict(inv,path=str(path),sha256=h))
    item=plan(targets,masters)
    c._cache_registry_once()
    require(set(c.execution_families())==set(c._load_deferred()["active"])=={F} and not c._promotion_ready_path(F).exists(),"Registry scope")
    no_wsl_solver_or_guard()
    project=PROJECT
    prior=None
    if args.refine_l4 or args.wider_l2:
        prior_state,prior_detail=state(PROJECT,item,api)
        require(prior_state=="COMPLETED","Prior trial not complete")
        caps=verified_refinement(item,prior_detail)
        previous=read(link.bind(pins,PRIOR_REPORT))
        require(previous["state"]=="COMPLETED" and previous["plan"]==item
                and previous["detail"]==prior_detail and previous["full_closure_proven"] is False,
                "Prior report mismatch")
        for f,h in ((Path(prior_detail["master_source"]),PRIOR_MASTER_SHA),
                    (PROJECT/LOG,PRIOR_LOG_SHA),(PROJECT/"standard_guard_exit.json",PRIOR_GUARD_SHA)):
            link.bind(pins,f,h)
        for f in (*INPUTS,INPUT_RECEIPT):link.bind(pins,PROJECT/f)
        prior={"actual_count":972,"extra_count":909,"extra_sector_counts":PRIOR_EXTRA_COUNTS,
               "refinement_caps":caps,"master_sha256":PRIOR_MASTER_SHA}
        item=plan(targets,masters,caps)
        project=REFINED_PROJECT
    if args.wider_l2:
        refined_state,refined_detail=state(REFINED_PROJECT,item,api)
        require(refined_state=="COMPLETED","Refined trial not complete")
        verify_refined_match(item,refined_detail)
        match=read(link.bind(pins,REFINED_REPORT,REFINED_REPORT_SHA))
        require(match["state"]=="COMPLETED" and match["status"]==STATUS
                and match["plan"]==item and match["detail"]==refined_detail
                and match["full_closure_proven"] is False,"Refined report mismatch")
        for f,h in ((Path(refined_detail["master_source"]),REFINED_MASTER_SHA),
                    (REFINED_PROJECT/LOG,REFINED_LOG_SHA),
                    (REFINED_PROJECT/"standard_guard_exit.json",REFINED_GUARD_SHA)):
            link.bind(pins,f,h)
        for f in (*INPUTS,INPUT_RECEIPT):link.bind(pins,REFINED_PROJECT/f)
        item,increases=wider_plan(item,targets,masters)
        prior={"initial_trial":prior,"refined_actual_count":63,"refined_exact_set_match":True,
               "refined_master_sha256":REFINED_MASTER_SHA,"refined_report_sha256":REFINED_REPORT_SHA,
               "newly_enlarged_sectors":increases,"strictly_nested":True}
        project=WIDER_PROJECT
    dest=ROOT/"vp05_stage5_s_truncated_union";dest.mkdir(exist_ok=True)
    report=dest/f"report_{time.time_ns()}.json"
    def save(st,detail):
        payload=dict(status=STATUS,plan=item,source_envelope_audit=audits,evidence=pins,project=str(project),prior_trial=prior,
                     state=st,detail=detail,formal_s_retention=0,full_closure_proven=False,promotion_ready=False,
                     synthetic_master_list=False,elapsed_s=time.monotonic()-started)
        atomic_json(report,payload)
        print(STATUS,json.dumps({"path":str(report),"state":st,"detail":detail,"elapsed_s":payload["elapsed_s"]}),flush=True)
    print("VP05_S_TRUNCATED_PLAN",json.dumps({k:v for k,v in item.items() if k not in ("mandatory","preferred")}|{"mandatory_count":len(targets),"preferred_count":len(masters),"source_envelope_audit":audits,"prior_trial":prior}),flush=True)
    st,detail=state(project,item,api)
    if st=="NEW":
        require(shutil.disk_usage(ROOT).free>=50_000_000_000,"SSD reserve")
        spec=api.build_family_spec(F)
        project.mkdir(exist_ok=False)
        api.export_kira_project(spec,project,seed=api.Seed(8,6,2),solver="masters",
                                mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt",
                                reduce_sectors=[255],top_level_sectors=[255],clean=False)
        (project/"jobs.yaml").write_text(render_jobs(item),encoding="utf-8")
        for f,k in (("mandatory.txt","mandatory"),("preferred.txt","preferred")):
            (project/f).write_text("\n".join(item[k])+"\n",encoding="utf-8")
        atomic_json(project/INPUT_RECEIPT,{"plan":item,"inputs":{f:digest(project/f) for f in INPUTS}})
        st,detail=state(project,item,api)
    save(st,detail)
    if st=="PREPARED" and not args.prepare_only:
        g.j.check_host();no_wsl_solver_or_guard()
        code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch",
                            "--project",str(project.resolve()),"--log",LOG,"--seconds",str(args.seconds)],cwd=c.ROOT).returncode
        st,detail=state(project,item,api)
        require(st in ("STOPPED","COMPLETED") and (code==0)==(st=="COMPLETED"),"Unexpected guard exit")
    for path,h in pins.items():require(link.sha(Path(path))==h,"Historical source changed")
    save(st,detail)
    return 2 if st=="STOPPED" else 0

def main():
    from examples.three_loop_master_basis_batch_controller import _controller_lock
    ap=argparse.ArgumentParser();ap.add_argument("--seconds",type=int,default=7200);ap.add_argument("--prepare-only",action="store_true")
    group=ap.add_mutually_exclusive_group()
    group.add_argument("--refine-l4",action="store_true")
    group.add_argument("--wider-l2",action="store_true")
    args=ap.parse_args();require(10<=args.seconds<=43200,"Diagnostic ceiling")
    with _controller_lock():return run(args)

if __name__=="__main__":raise SystemExit(main())
