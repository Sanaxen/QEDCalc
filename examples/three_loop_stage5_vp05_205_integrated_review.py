"""Update direct target linkage and audit exact global propagator permutations."""
import itertools
import json
import sys
import time
from collections import Counter
from fractions import Fraction
from examples.three_loop_stage5_vp05_203_independent_audit import F, decode, encode, file_hash, require

LINK_SHA="c2ebae29e10e8ea41b3b7cc3ea2d413014d4ef9567180a75170da26731768c34"
AUDIT_SHA="4f155ac527e71819e14f872b0437c65ac03f80eb334caef87d053c9d8f12efdb"
STATUS="VP05_205_INTEGRATED_SYMMETRY_REVIEW_NOT_RETENTION"


def sector(k):
    return sum(1<<i for i,v in enumerate(k) if v>0)


def image(k,perm):
    out=[0]*len(k)
    for i,j in enumerate(perm):out[j]=k[i]
    return tuple(out)


def canonical(v):
    return min(v,tuple(-x for x in v))


def det3(a):
    return (a[0][0]*(a[1][1]*a[2][2]-a[1][2]*a[2][1])
            -a[0][1]*(a[1][0]*a[2][2]-a[1][2]*a[2][0])
            +a[0][2]*(a[1][0]*a[2][1]-a[1][1]*a[2][0]))


def inverse3(a):
    d=det3(a)
    require(d!=0,"Singular matrix")
    return tuple(tuple(Fraction(a[(j+1)%3][(i+1)%3]*a[(j+2)%3][(i+2)%3]
        -a[(j+1)%3][(i+2)%3]*a[(j+2)%3][(i+1)%3],d)
        for j in range(3)) for i in range(3))


def permutations(vectors,masses):
    """Enumerate every unit-Jacobian affine map inducing a full line permutation.
    External momenta remain fixed. No inference from sampled kinematics."""
    n=len(vectors)
    lookup={(m,canonical(v)):i for i,(m,v) in enumerate(zip(masses,vectors))}
    require(len(lookup)==n,"Ambiguous line labels")
    base=next(ids for ids in itertools.combinations(range(n),3)
              if det3([vectors[i][:3] for i in ids]))
    A=[vectors[i][:3] for i in base];ai=inverse3(A)
    require(all(sum(A[i][k]*ai[k][j] for k in range(3))==int(i==j)
                for i in range(3) for j in range(3)),"Inverse")
    options=[[j for j in range(n) if masses[j]==masses[i]] for i in base]
    out={}
    for dst in itertools.product(*options):
        if len(set(dst))!=3:continue
        for signs in itertools.product((-1,1),repeat=3):
            b=[tuple(signs[h]*vectors[j][c]-(vectors[base[h]][c] if c>=3 else 0)
                for c in range(5)) for h,j in enumerate(dst)]
            mapping=tuple(tuple(sum(ai[i][k]*b[k][c] for k in range(3)) for c in range(5)) for i in range(3))
            if abs(det3([row[:3] for row in mapping]))!=1:continue
            perm=[];line_signs=[]
            for i,v in enumerate(vectors):
                transformed=tuple(sum(v[k]*mapping[k][c] for k in range(3))+(v[c] if c>=3 else 0) for c in range(5))
                j=lookup.get((masses[i],canonical(transformed)))
                if j is None:break
                perm.append(j);line_signs.append(1 if transformed==vectors[j] else -1)
            if len(perm)==n and len(set(perm))==n:
                p=tuple(perm)
                out.setdefault(p,dict(permutation=p,mapping=[[str(x) for x in row] for row in mapping],
                                      signs=line_signs,determinant=str(det3([row[:3] for row in mapping]))))
    require(tuple(range(n)) in out,"Identity permutation missing")
    return [out[p] for p in sorted(out)]


def cone(masters,s):
    return {k for k in masters if sector(k)&s==sector(k)}


def transfer(gap,historical,masters,maps):
    records=[]
    exact={k for k in masters if sector(k)==gap}
    for h in historical:
        src=h["sector"]
        if src.bit_count()!=gap.bit_count():continue
        for i,m in enumerate(maps):
            p=m["permutation"]
            if {image(k,p) for k in exact}!={k for k in masters if sector(k)==src}:continue
            if {image(k,p) for k in cone(masters,gap)}!=cone(masters,src):continue
            records.append(dict(destination_sector=src,map_index=i,
                historical_classification=h["historical_classification"],
                scope="seed-envelope and candidate-cone equivalence; historical evidence only"))
    return records


def run():
    from examples import three_loop_stage5_vp05_closure_target_linkage as link
    from examples import three_loop_stage5_vp05_203_coupled_witness as w
    from examples import three_loop_vp05_residual_identity as identity
    if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
    w.j.check_host()
    lp=link.ROOT/"vp05_stage5_closure_target_linkage"/"report_1798403418763058600.json"
    ap=link.ROOT/"vp05_stage5_205_independent_audit"/"report_1798422334043806500.json"
    old=link.load_pin(lp,LINK_SHA);audit=link.load_pin(ap,AUDIT_SHA)
    require(audit["status"]=="VP05_205_INDEPENDENT_EXACT_AUDIT_PASS_NOT_RETENTION"
            and audit["verified_pivots"]==4745 and audit["exact_targets"]==8,"Audit scope")
    pins=dict(old["evidence"])
    for p,h in audit["evidence"].items():
        require(p not in pins or pins[p]==h,"Evidence conflict")
        pins[p]=h
    pins[str(lp)]=LINK_SHA;pins[str(ap)]=AUDIT_SHA
    w.b.r.check_pins(pins)
    masters=link.keys(link.load_pin(link.MANIFEST,link.MANIFEST_SHA)["candidate_masters"])
    targets=link.keys([x["target"] for x in old["targets"]])
    rules={tuple(x["target"]):decode(x["remainder"]) for x in audit["reductions"]}
    require(len(masters)==63 and len(targets)==530 and len(rules)==8 and set(rules)<=targets
            and all(sector(k)==205 and k not in masters and set(v)<=masters for k,v in rules.items())
            and all(x["exact_identity"] for x in audit["reductions"]),"Audited rules")
    props=w.a.old.build_family_spec("VP05_full").propagators
    kernel=w.a.old.build_kernel(props)
    require(w.a.old.digest(kernel)==w.a.f.e.b.c.PIN,"Kernel")
    vectors=[]
    for prop in props:
        expr=identity.f.a.momentum(prop)
        v=tuple(expr.coeff(x) for x in identity.old.MOM)
        require(len(v)==5 and identity.sp.expand(expr-sum(c*x for c,x in zip(v,identity.old.MOM)))==0,"Momentum linearity")
        vectors.append(tuple(Fraction(int(c.p),int(c.q)) for c in v))
    maps=permutations(vectors,[prop.mass for prop in props])
    global_maps=[i for i,m in enumerate(maps) if {image(k,m["permutation"]) for k in masters}==masters]
    require(global_maps,"Identity master map")
    oldrows={tuple(x["target"]):dict(x) for x in old["targets"]}
    for k in rules:
        row=oldrows[k];row["direct_exact_evidence"]=row["direct_exact_evidence"]+["sector205_independent_audit"]
        row["direct_evidence_present"]=True
    direct={k for k,v in oldrows.items() if v["direct_evidence_present"]}
    # Transfer an audited coverage fact only when the entire candidate list is
    # permuted into itself. The inverse map sends any known RHS back to masters.
    transfers=[]
    for k in sorted(targets-direct):
        for i in global_maps:
            dst=image(k,maps[i]["permutation"])
            if dst in direct:
                transfers.append(dict(target=k,known_target=dst,map_index=i,source_evidence=oldrows[dst]["direct_exact_evidence"]))
                break
    covered=direct|{tuple(x["target"]) for x in transfers}
    bound=link.load_pin(link.BOUND,link.BOUND_SHA)
    historical=[x for x in bound["obligations"] if x["seed"]=="r8s6d2" and x["historical_local_evidence"]]
    gaps=[]
    for s0 in sorted(link.GAPS,key=lambda s:(s.bit_count(),s)):
        ks={k for k in targets if sector(k)==s0}
        rec=dict(sector=s0,union_targets=len(ks),direct=len(ks&direct),symmetry_covered=len(ks&covered),
                 unresolved=[list(k) for k in sorted(ks-covered)],historical_transfers=transfer(s0,historical,masters,maps),
                 formal_retention=False)
        gaps.append(rec);print("VP05_205_S_GAP",json.dumps(rec),flush=True)
    w.b.r.check_pins(pins);w.j.check_host()
    dest=link.ROOT/"vp05_stage5_205_integrated_review";dest.mkdir(exist_ok=True)
    result=dest/f"report_{time.time_ns()}.json"
    counts=dict(union_total=len(targets),direct_covered=len(direct),symmetry_transferred=len(transfers),
        covered=len(covered),s_gap_union=sum(x["union_targets"] for x in gaps),
        s_gap_uncovered=sum(len(x["unresolved"]) for x in gaps),full_permutations=len(maps),
        candidate_preserving_permutations=len(global_maps),
        historical_gap_transfers=sum(bool(x["historical_transfers"]) for x in gaps),formal_s_retention=0)
    w.j.cov.save_report(result,dict(status=STATUS,counts=counts,sector205_rules=[[k,encode(v)] for k,v in sorted(rules.items())],
        maps=maps,candidate_preserving_maps=global_maps,transfers=transfers,s_gaps=gaps,targets=list(oldrows.values()),
        evidence=pins,production_inserted=False,full_closure_proven=False,promotion_ready=False))
    print(STATUS,json.dumps(dict(counts,path=str(result))),flush=True)


if __name__=="__main__":
    run()
