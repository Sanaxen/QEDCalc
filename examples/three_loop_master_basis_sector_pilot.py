"""Generic exact-sector candidate-retention pilot against existing full closure.
Separate diagnostic output; never changes canonical audits or registry.
"""
import argparse,hashlib,json,subprocess,sys,re,math
from examples.three_loop_master_basis_batch_controller import _controller_lock
from pathlib import Path
from examples import three_loop_master_basis_candidate_closure as closure
from three_loop.master_basis_api import build_family_spec,export_kira_project,find_master_list,parse_integral
from three_loop.master_basis_batch import atomic_json
from three_loop.integral_family_classification import ROOT

FILES=("jobs.yaml","config/integralfamilies.yaml","config/kinematics.yaml","mandatory.txt","preferred.txt","qedcalc_master_basis_manifest.json")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def measure(project,log):
    metrics=project/"standard_guard_metrics.jsonl"
    receipt=project/"standard_guard_exit.json"
    result=json.loads(receipt.read_text(encoding="utf-8"))
    if result.get("success") is not True or result.get("reason")!="kira_exit" or result.get("kira_returncode")!=0:
        raise RuntimeError("Measurement requires completed guard receipt")
    rows=[json.loads(line) for line in metrics.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:raise RuntimeError("Empty metrics")
    for row in rows:
        if any(not isinstance(row.get(k),(int,float)) or not math.isfinite(row[k]) or row[k]<0 for k in ("elapsed_s","ram_bytes","swap_bytes","free_bytes")):
            raise RuntimeError("Invalid metric")
    times=[r["elapsed_s"] for r in rows]
    if times!=sorted(times):raise RuntimeError("Nonmonotone metrics")
    counts=[]
    with log.open(encoding="utf-8",errors="replace") as f:
        for line in f:
            m=re.search(r"(\d+) equations:\s*(\d+) zero \+ (\d+) independent",line)
            if m:
                total,zero,independent=map(int,m.groups())
                if total!=zero+independent:raise RuntimeError("Inconsistent equation count")
                counts.append(total)
    return {"samples":len(rows),"sampled_peak_wsl_ram_bytes":max(r["ram_bytes"] for r in rows),
            "initial_wsl_ram_bytes":rows[0]["ram_bytes"],
            "sampled_peak_swap_bytes":max(r["swap_bytes"] for r in rows),
            "min_free_bytes":min(r["free_bytes"] for r in rows),
            "guard_elapsed_s":result["elapsed_s"],"equation_counts":counts,
            "max_reported_equations":max(counts,default=None),
            "measurement_sha256":{str(p):sha(p) for p in (metrics,receipt,log)}}

def group_targets(family,targets):
    groups={}
    for target in targets:
        name,indices=parse_integral(target)
        if name!=family or len(indices)!=12:raise ValueError("Unexpected integral")
        sector=sum(1<<i for i,a in enumerate(indices) if a>0)
        if sector==0:raise ValueError("Zero sector candidate")
        groups.setdefault(sector,[]).append(target)
    if not groups or len(set(targets))!=len(targets):raise ValueError("Empty or duplicate target list")
    return dict(sorted(groups.items()))

def plan(family,baseline,envelope):
    spec=build_family_spec(family)
    stem=closure._stem(family,"masters",baseline,envelope)
    audit=closure.AUDIT_DIR/(stem+"_audit.json")
    manifest=closure.AUDIT_DIR/(stem+"_manifest.json")
    a=json.loads(audit.read_text(encoding="utf-8"))
    m=json.loads(manifest.read_text(encoding="utf-8"))
    if any(x.get("family")!=family or x.get("baseline_seed")!=baseline.tag or x.get("candidate_envelope")!=envelope.tag or x.get("solver")!="masters" for x in (a,m)):
        raise RuntimeError("Scope mismatch")
    if a.get("audit_pass") is not True or a.get("stable_under_one_axis_extensions") is not True:
        raise RuntimeError("Need stable full closure as comparison reference")
    targets=m["candidate_masters"]
    if m["closure_mode"]!="refined-candidate-only" or set(m["closure_targets"])!=set(targets):
        raise RuntimeError("Pilot limited to refined candidate-only closure")
    if a["candidate_master_count"]!=len(targets) or m["candidate_master_count"]!=len(targets):
        raise RuntimeError("Count mismatch")
    groups=group_targets(family,targets)
    rows=a["boundary_rows"]
    seeds=envelope.one_axis_extensions()
    if len(rows)!=3 or {r["seed"] for r in rows}!={s.tag for s in seeds}:
        raise RuntimeError("Boundary scope mismatch")
    pins={str(audit):sha(audit),str(manifest):sha(manifest)}
    reference={}
    for path in (Path(m["candidate_master_file"]),Path(m["source_union_target_file"])):
        pins[str(path)]=sha(path)
    if set(closure._read_integrals(Path(m["candidate_master_file"]),family))!=set(targets):raise RuntimeError("Candidate file mismatch")
    for seed in seeds:
        row=next(r for r in rows if r["seed"]==seed.tag)
        project=closure._project(family,"masters",baseline,seed)
        if not row.get("stable") or Path(row["project"]).resolve()!=project.resolve():
            raise RuntimeError("Invalid reference boundary")
        p,masters=find_master_list(project,family)
        mandatory=project/closure.MANDATORY_NAME
        if set(masters)!=set(targets) or set(closure._read_integrals(mandatory,family))!=set(targets):
            raise RuntimeError("Reference targets/masters changed")
        reference[seed.tag]=measure(project,project/"kira_masters_candidate_closure.log")
        pins.update(reference[seed.tag]["measurement_sha256"])
        for f in (p,mandatory,project/"jobs.yaml",project/"config/integralfamilies.yaml",project/"config/kinematics.yaml"):
            pins[str(f)]=sha(f)
    jobs=[{"seed":seed.tag,"sector":sector,"targets":ts} for seed in seeds for sector,ts in groups.items()]
    return spec,jobs,pins,reference

def state(project,item,family):
    if project.is_symlink():raise RuntimeError("Linked project")
    if not project.exists():return "new",None
    manifest=project/"sector_pilot_manifest.json"
    data=json.loads(manifest.read_text(encoding="utf-8"))
    if data["item"]!=item or set(data["sha256"])!=set(FILES) or any(sha(project/f)!=h for f,h in data["sha256"].items()):
        raise RuntimeError("Pilot input changed")
    receipt=project/"standard_guard_exit.json"
    if not receipt.exists():
        if any((project/f).exists() for f in ("standard_guard_metrics.jsonl","standard_guard_running.lock","standard_guard_host_stop","sector_pilot.log","results","tmp","sectormappings")):
            raise RuntimeError("Interrupted project; preserve and review")
        return "prepared",None
    result=json.loads(receipt.read_text(encoding="utf-8"))
    if result.get("success") is not True or result.get("kira_returncode")!=0 or result.get("reason")!="kira_exit":
        return "stopped",result
    p,masters=find_master_list(project,family)
    # Lower-sector masters may be returned, so report exact sector equality
    # separately from all unexpected masters.
    actual=group_targets(family,masters) if masters else {}
    expected=set(item["targets"])
    exact=set(actual.get(item["sector"],[]))
    return "completed",{"exact_sector_match":exact==expected,"missing":sorted(expected-exact),"extra":sorted(exact-expected),"all_masters":masters,"source":str(p),"source_sha256":sha(p),"guard":result,"measurement":measure(project,project/"sector_pilot.log")}

def run(args):
    baseline=closure._parse_seed(args.baseline)
    envelope=closure._parse_seed(args.envelope)
    spec,jobs,pins,reference=plan(args.family,baseline,envelope)
    print("SECTOR_PILOT_PLAN",json.dumps({"jobs":jobs,"reference_pins":pins,"reference_measurements":reference}),flush=True)
    if args.mode=="plan":return 0
    records=[]
    expected_by_seed={seed.tag:{t for item in jobs if item["seed"]==seed.tag for t in item["targets"]} for seed in envelope.one_axis_extensions()}
    for item in jobs:
        project=ROOT/"output"/f"kira_{args.family.lower()}_sector_pilot_{baseline.tag}_{envelope.tag}_{item['seed']}_sec{item['sector']}"
        status,detail=state(project,item,args.family)
        if status=="new":
            project.mkdir(exist_ok=False)
            seed=closure._parse_seed(item["seed"])
            export_kira_project(spec,project,seed=seed,solver="masters",mandatory_file="mandatory.txt",preferred_masters_file="preferred.txt",reduce_sectors=[item["sector"]],top_level_sectors=[item["sector"]],clean=False)
            for f in ("mandatory.txt","preferred.txt"):
                (project/f).write_text("\n".join(item["targets"])+"\n",encoding="utf-8")
            atomic_json(project/"sector_pilot_manifest.json",{"item":item,"sha256":{f:sha(project/f) for f in FILES}})
            status,detail=state(project,item,args.family)
        if status=="prepared":
            code=subprocess.run([sys.executable,"-m","examples.three_loop_master_basis_guard_launch","--project",str(project),"--log","sector_pilot.log"],cwd=ROOT).returncode
            status,detail=state(project,item,args.family)
            if code!=0 or status!="completed":
                print("SECTOR_PILOT_STOP",json.dumps({"item":item,"status":status,"detail":detail,"exit":code}),flush=True)
                return 1
        if status!="completed":return 1
        print("SECTOR_PILOT_RESULT",json.dumps({"item":item,"detail":detail}),flush=True)
        records.append({"item":item,"detail":detail})
        if any(sha(Path(p))!=h for p,h in pins.items()):raise RuntimeError("Reference changed")
    comparisons={}
    for seed,expected in expected_by_seed.items():
        selected=[r for r in records if r["item"]["seed"]==seed]
        measures=[r["detail"]["measurement"] for r in selected]
        actual={m for r in selected for m in r["detail"]["all_masters"]}
        exact=all(r["detail"]["exact_sector_match"] for r in selected)
        full=reference[seed]
        comparisons[seed]={"jobs":len(selected),"exact_sector_match":exact,
            "union_match":actual==expected,"union_missing":sorted(expected-actual),"union_extra":sorted(actual-expected),
            "full_sampled_peak_wsl_ram_bytes":full["sampled_peak_wsl_ram_bytes"],
            "split_sampled_peak_wsl_ram_bytes":max(m["sampled_peak_wsl_ram_bytes"] for m in measures),
            "full_guard_elapsed_s":full["guard_elapsed_s"],
            "split_guard_elapsed_s":sum(m["guard_elapsed_s"] for m in measures),
            "full_max_reported_equations":full["max_reported_equations"],
            "split_max_reported_equations":max((m["max_reported_equations"] for m in measures if m["max_reported_equations"] is not None),default=None),
            "full_samples":full["samples"],"split_samples":sum(m["samples"] for m in measures)}
    report={"status":"SECTOR_PILOT_COMPARISON_NOT_CLOSURE","family":args.family,
            "baseline":baseline.tag,"envelope":envelope.tag,"reference_pins":pins,
            "reference_measurements":reference,"records":records,"comparisons":comparisons,
            "full_closure_proven_by_split":False}
    path=closure.AUDIT_DIR/f"{args.family.lower()}_{baseline.tag}_{envelope.tag}_sector_pilot_comparison.json"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8"))!=report:raise RuntimeError("Existing comparison differs")
    else:atomic_json(path,report)
    print("SECTOR_PILOT_COMPARISON",json.dumps({"comparisons":comparisons,"report":str(path),"sha256":sha(path),"full_closure_proven_by_split":False}),flush=True)
    return 0 if all(v["exact_sector_match"] and v["union_match"] for v in comparisons.values()) else 2

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("plan","run"))
    p.add_argument("--family",required=True)
    p.add_argument("--baseline",required=True)
    p.add_argument("--envelope",required=True)
    args=p.parse_args()
    if args.mode=="run":
        with _controller_lock():
            raise SystemExit(run(args))
    raise SystemExit(run(args))
