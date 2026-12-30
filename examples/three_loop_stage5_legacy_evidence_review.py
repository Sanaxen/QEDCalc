"""Read-only re-audit of seven legacy registrations; no new IBP or promotion."""
from pathlib import Path
import re
import time
from three_loop import master_basis_api as api
from three_loop.vp05_registration_policy import require, sha, read, scoped
from three_loop.kira_form_parser import iter_kira_form_rules

COUNTS = dict(Q01=60, Q02=17, Q05=13, Q07=25, Q08=12, Q09=17, Q10=13)
SOLVERS = ("ordinary", "firefly", "masters")

def key(family, indices):
    require(len(indices) == 12 and all(type(i) is int for i in indices), "Invalid integral indices")
    return family + "[" + ",".join(map(str, indices)) + "]"

def compare(base, other):
    return {"count": len(other), "missing": sorted(base-other), "extra": sorted(other-base),
            "exact_set_match": base == other}

class Evidence:
    def __init__(self, root):
        self.root = root.resolve()
        self.output = self.root / "output"
        self.audit = self.output / "three_loop_integral_family_audit"
        self.pins = {}

    def pin(self, path):
        p = scoped(self.root, path)
        h = sha(p)
        name = p.relative_to(self.root).as_posix()
        require(self.pins.get(name, h) == h, "Evidence changed: " + name)
        self.pins[name] = h
        return p

    def json(self, name):
        return read(self.pin(self.audit / name))

    def masters(self, path, family):
        p = self.pin(path)
        values = api.parse_masters_final(p, family)
        require(bool(values), "Empty master/target list: " + str(p))
        return {key(family, api.parse_integral(v)[1]) for v in values}

    def raw(self, project, family, reported=None):
        result = project / "results" / family
        paths = [result / n for n in ("masters.final", "masters", "master")]
        if reported:
            p = self.pin(reported)
            require(p.is_relative_to(project.resolve()), "Master source outside expected project")
            paths.insert(0, p)
        candidates = list(dict.fromkeys(p.resolve() for p in paths if p.is_file()))
        require(candidates, "No raw master file: " + str(result))
        # Prefer the audit's explicit file or masters.final; initiate-only lists
        # can differ from a later final list and are not interchangeable.
        return self.masters(candidates[0], family)

    def unchanged(self):
        for name, digest in self.pins.items():
            require(sha(scoped(self.root, name)) == digest, "Evidence changed: " + name)

def closure(base, targets, rules):
    """Structural closure only: do not claim independent coefficient/IBP replay."""
    unresolved, cycles, done, active = set(), set(), set(), set()
    def visit(k):
        if k in base or k in done:
            return
        if k in active:
            cycles.add(k)
            return
        if k not in rules:
            unresolved.add(k)
            return
        active.add(k)
        for child in rules[k]:
            visit(child)
        active.remove(k)
        done.add(k)
    for target in targets:
        visit(target)
    return {"required": len(targets), "master": len(targets & base),
            "explicit_rules": len((targets-base) & rules.keys()),
            "unresolved": sorted(unresolved), "cycles": sorted(cycles),
            "structurally_closed": not unresolved and not cycles}

def form_closure(e, path, family, base, targets):
    rules = {}
    for rule in iter_kira_form_rules(e.pin(path), family=family):
        lhs = key(family, rule.lhs.indices)
        require(lhs not in rules, "Duplicate FORM rule: " + lhs)
        require(rule.is_zero or rule.terms, "Invalid FORM rule: " + lhs)
        rules[lhs] = {key(family, t.integral.indices) for t in rule.terms}
    return closure(base, targets, rules)

def project(e, family, solver, seed):
    suffix = "" if solver == "ordinary" else "_" + solver
    return e.output / ("kira_" + family.lower() + suffix + "_" + seed)

def configs(e, path):
    return {name: sha(e.pin(path / "config" / name))
            for name in ("integralfamilies.yaml", "kinematics.yaml")}

def axis(row, e, family, base, proj, audit, seed, cfg, target=None):
    actual = e.raw(proj, family, audit.get("masters_final"))
    row.update(seed=seed, **compare(base, actual))
    row["config_matches_baseline"] = configs(e, proj.parent if family=="Q01_full" else proj) == cfg
    row["historical_audit_pass"] = audit.get("audit_pass", audit.get("pass")) is True
    copy = audit.get("master_copy")
    if copy:
        require(e.masters(copy,family)==actual,"Historical copy/raw mismatch")
    job = proj.parent / ("jobs_" + target.name.removesuffix("_targets") + ".yaml") if family=="Q01_full" else proj / "jobs.yaml"
    if job.is_file() or target:
        data = e.pin(job).read_text(encoding="utf-8-sig")
        bounds = re.fullmatch(r"r(\d+)s(\d+)d(\d+)",seed).groups()
        require(family in data and all(re.search(r"\b"+k+r":\s*"+v+r"\b",data)
                for k,v in zip("rsd",bounds)), "Job seed identity mismatch")
        if target:
            require("select_mandatory_list" in data and target.name in data,"Job target identity mismatch")
    if target:
        targetset = e.masters(target, family)
        form = audit.get("form_export")
        require(form, "Missing FORM reference")
        form = e.pin(form)
        require(form.is_relative_to(proj.resolve()), "FORM outside boundary project")
        row["target_closure"] = form_closure(e, form, family, base, targetset)
        log = (proj.parent / (target.name.removesuffix("_targets") + ".log")
               if family=="Q01_full" else proj / ("q02_firefly_final17_" + seed + ".log"))
        text = e.pin(log).read_text(encoding="utf-8",errors="replace")
        reported = {key(family,api.parse_integral(k)[1]) for k in re.findall(
            r"This requested integral is a master integral:\s*("+re.escape(family)+r"\s*\[[^\]]+\])",text)}
        row["log_reported_masters"] = sorted(reported)
        row["log_reported_noncanonical"] = sorted(reported-base)
        row["unresolved_also_log_master"] = sorted(set(row["target_closure"]["unresolved"]) & reported)
        row["raw_extra_in_mandatory"] = sorted((actual-base)&targetset)
        row["raw_extra_outside_mandatory"] = sorted((actual-base)-targetset)
        if family=="Q02_full":
            row["master_file_inventory"]=master_file_inventory(e,proj,family,base,targetset)
            row["log_master_count_markers"]=[int(x) for x in re.findall(r"Number of master integrals:\s*(\d+)",text)]
            require(targetset == e.masters(e.audit / "q02_firefly_master_union_targets.txt",family),"Q02 union target mismatch")
        else:
            require(e.masters(proj.parent / "q01_944_targets",family)<=targetset,"Q01 native target missing")
        row["mandatory_target_count_matches"] = len(targetset) == audit.get("mandatory_union_targets", audit.get("joint_mandatory_targets"))
        row["historical_execution_pass"] = audit.get("execution_pass") is True
        row["basis_in_targets"] = base <= targetset
    return row["exact_set_match"] and row["config_matches_baseline"] and row["historical_audit_pass"] and (
        not target or (row["target_closure"]["structurally_closed"] and row["mandatory_target_count_matches"]
                       and row["historical_execution_pass"] and row["basis_in_targets"]))

def completed_log(text):
    return "Total time:" in text and not any(x in text for x in (
        "Validation failed:","terminate called","Segmentation fault","Traceback (most recent call last)"))

def reported_masters(text,family):
    return {key(family,api.parse_integral(k)[1]) for k in re.findall(
        r"This requested integral is a master integral:\s*("+re.escape(family)+r"\s*\[[^\]]+\])",text)}

def check_legacy_target_scope(a,m,ra,union,base):
    # Old manifests predate closure_mode. The mode is determined by the
    # actual declared closure list, not by an assumed default.
    for obj in (a,m,ra):
        if "closure_mode" in obj:
            require(obj["closure_mode"]=="union-plus-candidate","Unexpected historical closure mode")
    targets=set(m["closure_targets"])
    require(targets==union|base and len(targets)==len(m["closure_targets"])==a["closure_target_count"]==ra["closure_target_count"],
            "Closure target scope")
    return targets

def master_file_inventory(e,proj,family,base,targets):
    out={}
    for name in ("masters","master","masters.final"):
        path=proj/"results"/family/name
        if path.is_file():
            raw={key(family,api.parse_integral(v)[1]) for v in api.parse_masters_final(e.pin(path),family)}
            info=compare(base,raw)
            info["noncanonical_selected"]=sorted((raw-base)&targets)
            out[name]=info
    return out

def candidate_review(e, short, out):
    """Review the actual later FireFly candidate closure, not the initial seed."""
    from examples import three_loop_master_basis_candidate_closure as cc
    family = short+"_full"
    baseline = "r8s3d0"
    envelope = {"Q05":"r8s3d2","Q07":"r8s4d2","Q09":"r8s3d2"}[short]
    stem = "three_loop_"+family.lower()+"_firefly_"+baseline+"_candidate_"+envelope+"_closure"
    a=e.json(stem+"_audit.json")
    m=e.json(stem+"_manifest.json")
    ra=e.json(stem+"_reaudit.json")
    out["historical_reaudit_summary"]={k:v for k,v in ra.items() if k not in ("boundary_rows","evidence")}
    require(ra.get("stage")=="master_basis_candidate_closure_reaudit"
            and ra.get("family")==family and ra.get("solver")=="firefly" and ra.get("baseline_seed")==baseline
            and ra.get("candidate_envelope")==envelope and ra.get("audit_pass") is True
            and ra.get("stable_under_one_axis_extensions") is True and not ra.get("errors"),"Candidate closure re-audit")
    out["original_text_audit_pass"]=a.get("audit_pass")
    for k in ("family","solver","baseline_seed","candidate_envelope","candidate_master_file","candidate_master_count",
              "closure_target_count","union_reduction_audit","source_union_target_file","union_target_count"):
        require(m.get(k)==a.get(k)==ra.get(k),"Candidate manifest/re-audit mismatch: "+k)
    base=e.masters(a["candidate_master_file"],family)
    out.update(baseline_count=len(base),baseline_masters=sorted(base),baseline_kind="firefly_union_candidate")
    require(len(base)==COUNTS[short]==a["candidate_master_count"] and set(m["candidate_masters"])==base,
            "Candidate identity or cardinality")
    u=read(e.pin(a["union_reduction_audit"]))
    require(u.get("family")==family and u.get("solver")=="firefly" and u.get("audit_pass") is True
            and u.get("required_envelope")==envelope and u.get("baseline_seed")==baseline
            and set(u["candidate_masters"])==base and e.pin(u["candidate_master_copy"])==e.pin(a["candidate_master_file"]),
            "Union candidate identity")
    union=e.masters(a["source_union_target_file"],family)
    require(e.pin(u["source_target_file"])==e.pin(a["source_union_target_file"])
            and len(union)==u["mandatory_target_count"]==a["union_target_count"],"Union target identity")
    targets=check_legacy_target_scope(a,m,ra,union,base)
    out["closure_mode_from_actual_sets"]="union-plus-candidate"
    rawp=Path(u["project"])
    require(rawp.resolve()==(e.output/("kira_"+family.lower()+"_firefly_union_"+baseline)).resolve(),"Union project identity")
    require(e.raw(rawp,family,u.get("masters_final"))==base,"Union raw master mismatch")
    require(e.masters(rawp/"mandatory_union_targets.txt",family)==union,"Union mandatory scope")
    cfg=configs(e,rawp)
    seeds=api.Seed(*(int(x) for x in re.fullmatch(r"r(\d+)s(\d+)d(\d+)",envelope).groups())).one_axis_extensions()
    require(len(ra["boundary_rows"])==3 and {r["seed"] for r in ra["boundary_rows"]}=={s.tag for s in seeds},
            "Candidate re-audit boundary scope")
    passed=[]
    for seed in seeds:
        old=next(r for r in ra["boundary_rows"] if r["seed"]==seed.tag)
        proj=e.output/("kira_"+family.lower()+"_firefly_candidate_closure_"+baseline+"_"+seed.tag)
        row={"seed":seed.tag};out["axes"].append(row)
        try:
            require(Path(old["project"]).resolve()==proj.resolve(),"Boundary project reference")
            require(e.masters(proj/cc.MANDATORY_NAME,family)==targets,"Boundary mandatory scope")
            path,raw,mode=api.find_or_infer_masters(proj,family,mandatory_targets=sorted(targets))
            require(e.pin(path)==e.pin(old["masters_final"]),"Boundary master evidence reference")
            actual=set(raw)
            row.update(compare(base,actual))
            row["master_source_mode"]=mode
            row["master_file_inventory"]=master_file_inventory(e,proj,family,base,targets)
            row["initial_selected_noncanonical"]=sorted(set().union(*(set(x["noncanonical_selected"])
                for x in row["master_file_inventory"].values())))
            row["config_matches_baseline"]=configs(e,proj)==cfg
            require(e.pin(old["mandatory_file"])==e.pin(proj/cc.MANDATORY_NAME),"Historical mandatory path")
            job=e.pin(proj/"jobs.yaml").read_text(encoding="utf-8-sig")
            require(family in job and cc.MANDATORY_NAME in job and "select_mandatory_list" in job
                    and re.search(r"run_firefly:\s*true",job) and all(re.search(r"\b"+k+r":\s*"+str(v)+r"\b",job)
                        for k,v in zip("rsd",(seed.r,seed.s,seed.d))),"Boundary job identity")
            log=e.pin(old["kira_log"])
            require(log.is_relative_to(proj.resolve()),"Boundary log outside project")
            log_text=log.read_text(encoding="utf-8",errors="replace")
            row["completion_marker_only"]=completed_log(log_text)
            row["log_reported_noncanonical"]=sorted(reported_masters(log_text,family)-base)
            guard=proj/"standard_guard_exit.json"
            if guard.exists():
                g=read(e.pin(guard))
                require(g.get("success") is True and g.get("kira_returncode")==0 and g.get("reason")=="kira_exit",
                        "Boundary guard completion")
                row["guard_verified"]=True
            else:row["guard_verified"]=False
            resolved=targets-base
            row["resolved_nonmaster_count"]=len(resolved)
            require(old.get("kira_completed") is True and old.get("stable") is True and not old.get("error")
                    and old.get("master_count")==len(base) and old.get("candidate_master_count")==len(base)
                    and old.get("mandatory_count")==len(targets) and old.get("resolved_nonmaster_count")==len(resolved)
                    and set(old["resolved_nonmaster"])==resolved
                    and all(not old.get(k) for k in ("missing_candidate_masters","extra_masters","missing_mandatory_targets","extra_mandatory_targets")),
                    "Historical re-audit target classification")
            row["operational_mandatory_selection_evidence"]=True
            row["explicit_symbolic_reduction_replayed"]=False
            passed.append(row["exact_set_match"] and row["config_matches_baseline"]
                          and row["completion_marker_only"] and not row["log_reported_noncanonical"]
                          and not row["initial_selected_noncanonical"])
        except (ValueError,FileNotFoundError,KeyError,OSError,TypeError) as exc:
            row["error"]=str(exc);passed.append(False)
    require(len(passed)==3 and all(passed),"Candidate closure evidence requires review")
    out["evidence_mode"]="historical-completed-mandatory-selection-and-exact-master-set"
    out["explicit_symbolic_reduction_replayed"]=False

def review(e, short, out):
    family, n = short + "_full", COUNTS[short]
    lower = short.lower()
    if short in ("Q05","Q07","Q09"):
        return candidate_review(e,short,out)
    if short == "Q01":
        proj = e.output / "kira_q01_full_demand_r9s3d0"
        record = read(e.pin(proj / "q01_projected_amplitude_kira_master_basis.json"))
        require(record.get("pass") is True, "Q01 baseline historical audit")
        base = {key(family, t["indices"]) for t in record["basis_terms"]}
        proj = e.output / "kira_q01_full_demand_r9s3d0"
        aggregate = read(e.pin(proj / "q01_exact944_seed_boundary_complete_audit.json"))
        require(aggregate.get("pass") is True and aggregate.get("all_three_axes_stable") is True,
                "Q01 aggregate")
        plans = []
        for seed, backend in (("r10s3d0","fermat"),("r9s4d0","firefly"),("r9s3d1","firefly")):
            stem = "q01_exact944_" + seed + ("_firefly" if backend=="firefly" else "") + "_boundary"
            alt = proj / ("exact944_" + seed + "_" + backend)
            a = read(e.pin(proj / (stem + "_audit.json")))
            plans.append((seed, alt, a, proj / (stem + "_targets")))
        cfg = configs(e, proj)
        # Q01 canonical basis is the demand-reduction projected basis;
        # the original broad raw master list need not be that basis.
        out["baseline_kind"] = "historical_projected_amplitude_basis"
    elif short == "Q02":
        a = e.json("three_loop_q02_firefly_master_union_reduction_audit.json")
        require(a.get("audit_pass") is True, "Q02 baseline historical audit")
        base = e.masters(e.audit / "q02_firefly_master_union_masters.txt", family)
        proj = e.output / "kira_q02_full_firefly_master_union"
        require(e.raw(proj, family, a.get("masters_final")) == base, "Q02 baseline raw mismatch")
        cfg = configs(e, proj)
        ag = e.json("three_loop_q02_firefly_final17_boundary_aggregate_audit.json")
        require(ag.get("audit_pass") is True, "Q02 aggregate")
        plans = []
        for seed in ("r10s4d2","r9s5d2","r9s4d3"):
            alt = e.output / ("kira_q02_full_firefly_final17_" + seed)
            a = e.json("three_loop_q02_firefly_final17_" + seed + "_boundary_audit.json")
            plans.append((seed, alt, a, alt / "q02_firefly_final17_boundary_targets"))
    else:
        baseline = api.build_family_spec(family).baseline_seed
        seed = baseline.tag
        ext = [s.tag for s in baseline.one_axis_extensions()]
        dedicated = short in ("Q05","Q08","Q10")
        if dedicated:
            a = e.json("three_loop_" + lower + "_kira_" + seed + "_audit.json")
            require(a.get("audit_pass", a.get("pass")) is True, "Dedicated baseline audit")
            base = e.masters(e.audit / (lower + "_" + seed + "_masters.txt"),family)
            proj = project(e,family,"ordinary",seed)
            require(e.raw(proj,family,a.get("masters_final")) == base,"Dedicated baseline raw mismatch")
            cfg = configs(e,proj)
        if short in ("Q08","Q10"):
            ag = e.json("three_loop_" + lower + "_kira_seed_boundary_audit.json")
            require(ag.get("audit_pass") is True and ag.get("stable_under_tested_one_axis_seed_extensions") is True,
                    "Dedicated aggregate")
            plans = [(s,project(e,family,"ordinary",s),
                      e.json("three_loop_" + lower + "_kira_" + s + "_boundary_audit.json"),None) for s in ext]
        else:
            candidates = []
            for solver in SOLVERS:
                name = "three_loop_" + family.lower() + "_" + solver + "_" + seed + "_boundary_aggregate_audit.json"
                if (e.audit / name).is_file():
                    candidates.append((solver,e.json(name)))
            require(candidates,"Missing generic aggregate")
            # Prefer an actually stable aggregate; review every such candidate,
            # never select a master list on count alone.
            stable = [(s,a) for s,a in candidates if a.get("audit_pass") is True
                      and len(a.get("boundary_rows",[])) == 3
                      and all(r.get("stable") is True for r in a["boundary_rows"])]
            out["generic_aggregates"] = [{"solver":s,"historical_audit_pass":a.get("audit_pass"),
                                          "boundary_rows":a.get("boundary_rows")} for s,a in candidates]
            require(stable,"No historically stable generic aggregate")
            plans = []
            for solver,a in stable:
                require(a.get("family")==family and a.get("baseline_seed")==seed,"Generic aggregate identity")
                source = e.masters(a["baseline_master_source"],family)
                if not dedicated:
                    base = source
                    # Resolve the historical baseline source against actual raw
                    # projects; multiple matches must have identical configs.
                    matching = []
                    for bs in SOLVERS:
                        bp = project(e,family,bs,seed)
                        if bp.is_dir():
                            try:
                                if e.raw(bp,family)==source: matching.append(configs(e,bp))
                            except (ValueError,FileNotFoundError):
                                continue
                    require(matching and all(m==matching[0] for m in matching),"No unambiguous raw baseline")
                    cfg = matching[0]
                    dedicated = True
                require(source==base,"Generic aggregate baseline conflict")
                boundary_solver = a.get("boundary_solver",solver)
                require(boundary_solver in SOLVERS,"Unknown boundary solver")
                require({r["seed"] for r in a["boundary_rows"]}==set(ext),"Generic seed scope")
                for s in ext:
                    name = "three_loop_" + family.lower() + "_" + boundary_solver + "_" + s + "_generic_audit.json"
                    plans.append((s,project(e,family,boundary_solver,s),e.json(name),None))
    out["baseline_count"] = len(base)
    out["baseline_masters"] = sorted(base)
    require(len(base)==n,"Registered cardinality mismatch")
    passed = []
    for s,p,a,t in plans:
        row = {}
        out["axes"].append(row)
        try:
            passed.append(axis(row,e,family,base,p,a,s,cfg,t))
        except (ValueError,FileNotFoundError,KeyError,OSError) as exc:
            row.update(seed=s,error=str(exc))
            passed.append(False)
    require(len(passed)>=3 and all(passed),"One or more boundary evidence checks did not pass")

def main():
    from examples import three_loop_master_basis_batch_controller as c
    from examples import test_three_loop_stage4_registration as ids
    from examples.three_loop_stage5_vp05_s_local_candidate_check import no_wsl_solver_or_guard
    from three_loop import vp03_operational_review_policy as vp03, vp05_registration_policy as vp05
    from three_loop.master_basis_schedule import build_master_basis_schedule
    from three_loop.integral_family_classification import load_topologies
    from three_loop.master_basis_batch import atomic_json
    with c._controller_lock():
        no_wsl_solver_or_guard()
        c._cache_registry_once()
        schedule = build_master_basis_schedule(load_topologies())
        completed = {r["canonical_family_id"]:r for r in schedule["completed"]}
        expected = ids.LEGACY|ids.NEW|ids.STAGE5A|ids.STAGE5_Q23|ids.STAGE5_Q30|ids.STAGE5_LBL02|ids.STAGE5_VP05
        require(schedule["audit_pass"] and {f:r["master_basis_id"] for f,r in completed.items()}==expected
                and schedule["complete_diagram_coverage"]==72 and not schedule["schedule"]
                and not schedule["open_mathematical_reviews"] and not c._load_deferred()["active"],
                "Registry scope")
        require(completed[vp03.FAMILY]["master_basis_certification"]==vp03.metadata()
                and completed[vp05.FAMILY]["master_basis_certification"]==vp05.metadata(),"Registry certification")
        receipt = Evidence(c.ROOT)
        a = receipt.json("three_loop_vp03_operational_review_verified.json")
        require(a.get("status")=="VP03_OPERATIONAL_REVIEW_VERIFIED" and a.get("family")==vp03.FAMILY
                and a.get("basis_id")==vp03.BASIS and all(a.get(k)==v for k,v in vp03.metadata().items())
                and len(set(a["cross_seed_matches"]))==20 and a.get("registered_families")==45
                and a.get("registered_diagrams")==72 and a.get("deferred")==0
                and set(a["legacy_unreaudited_families"])=={s+"_full" for s in COUNTS},"VP03 host receipt")
        old = receipt.json("three_loop_stage4_promotion_review.json")
        require(len(old["families"])==45 and len({r["family"] for r in old["families"]})==45
                and {r["family"] for r in old["families"] if r["status"]=="LEGACY_REGISTERED_NOT_REAUDITED"}
                =={s+"_full" for s in COUNTS},"Stage4 legacy scope")
        rows = []
        for s,n in COUNTS.items():
            row = {"family":s+"_full","basis_id":s+"_final"+str(n),"axes":[]}
            e = Evidence(c.ROOT)
            try:
                review(e,s,row)
                e.unchanged()
                row["status"]="LEGACY_FINITE_BOUNDARY_EVIDENCE_MATCH"
            except (ValueError,FileNotFoundError,KeyError,OSError,TypeError,RecursionError) as exc:
                row.update(status="REVIEW_REQUIRED",reason=str(exc))
                row["candidate_files"] = sorted(p.name for p in e.audit.glob("*"+s.lower()+"*") if p.is_file())[:100]
            row["evidence_sha256"]=e.pins
            rows.append(row)
            print("LEGACY_REVIEW",s,row["status"],row.get("reason",""),flush=True)
        receipt.unchanged()
        count = sum(r["status"]=="LEGACY_FINITE_BOUNDARY_EVIDENCE_MATCH" for r in rows)
        path=c.AUDIT_DIR/f"three_loop_stage5_legacy_evidence_review_{time.time_ns()}.json"
        atomic_json(path,{"status":"READ_ONLY_LEGACY_EVIDENCE_REVIEW","matched":count,"required":7,
                          "registry_mutated":False,"solver_executed":False,"global_independence_proven":False,
                          "independent_ibp_replay":False,"receipt_sha256":receipt.pins,"families":rows})
        print("LEGACY_REVIEW_REPORT",path,flush=True)
        print(f"LEGACY_EVIDENCE_REVIEW {count}/7; {7-count} review required; registry unchanged",flush=True)
        return 0 if count==7 else 2

if __name__=="__main__":
    raise SystemExit(main())
