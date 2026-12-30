"""Diagram-independent native exact coefficient synthesis and independent audit.

Adapters supply projected/bridge factors and a reduction graph in registered
coordinates. No solver, projection, or archive promotion is performed here.
The old Fermat backend is deliberately not used.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

import sympy as sp
from sympy.external.gmpy import GROUND_TYPES


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def atomic_json(path, obj):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(obj, stream, ensure_ascii=False, separators=(",", ":"))
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


@dataclass(frozen=True)
class CoefficientJob:
    diagram: str
    family: str
    basis_id: str
    masters: tuple[tuple[int, ...], ...]  # registered order
    symbols: tuple[str, ...]
    points: tuple[tuple[int, ...], ...]  # (prime, value per symbol)
    native_count: int
    expected_targets: frozenset
    raw: dict  # target -> tuple[(projected coefficient, bridge coefficient)]
    rules: dict  # target -> tuple[(reduction coefficient, child)]
    zeros: frozenset
    bindings: dict  # immutable input/evidence identifiers


class ExactField:
    def __init__(self, names, points):
        require(bool(names) and len(set(names)) == len(names)
                and all(re.fullmatch(r"[A-Za-z_]\w*",n,re.ASCII) for n in names),
                "invalid coefficient symbols")
        self.names=tuple(names)
        self.symbols=tuple(sp.Symbol(n) for n in names)
        self.points=tuple(tuple(p) for p in points)
        require(len(self.points)>=3 and len({p[0] for p in self.points})==len(self.points)
                and all(len(p)==len(names)+1 and all(type(x) is int for x in p)
                        and sp.isprime(p[0]) for p in self.points), "invalid independent field points")
        self.field=sp.QQ.frac_field(*self.symbols)
        self.ring=self.field.field.ring

    def exact(self, expr):
        require(isinstance(expr,sp.Expr) or type(expr) is int,"coefficient must be exact expression")
        expr=sp.sympify(expr)
        require(expr.free_symbols <= set(self.symbols) and not expr.has(sp.Float),
                "unexpected symbol or floating point coefficient")
        return self.field.from_sympy(expr)

    def encode(self,value):
        return {"numerator":[[list(k),str(v)] for k,v in value.numer.terms()],
                "denominator":[[list(k),str(v)] for k,v in value.denom.terms()]}

    def decode(self,obj):
        def poly(terms):
            out={}
            for key,value in terms:
                require(len(key)==len(self.names) and all(type(x) is int and x>=0 for x in key),
                        "bad polynomial monomial")
                k=tuple(key)
                require(k not in out and isinstance(value,str)
                        and re.fullmatch(r"-?\d+(?:/\d+)?",value),"bad polynomial coefficient")
                n,_,d=value.partition("/")
                out[k]=sp.QQ(int(n),int(d or "1"))
                require(out[k]!=0,"explicit zero monomial")
            return self.ring.from_dict(out)
        n,d=poly(obj["numerator"]),poly(obj["denominator"])
        require(bool(d),"zero denominator")
        v=self.field.field.new(n,d)
        require(self.encode(v)==obj,"noncanonical polynomial pair")
        return v

    def pairwise_sum(self, values):
        work=list(values)
        if not work:
            return self.field.zero
        while len(work)>1:
            work=[work[i]+work[i+1] if i+1<len(work) else work[i] for i in range(0,len(work),2)]
        return work[0]

    def evaluator(self, point):
        prime,*values=point
        env=dict(zip(self.symbols,values))

        @lru_cache(maxsize=32768)
        def ev(expr):
            expr=sp.sympify(expr)
            if expr.is_Rational:
                return int(expr.p)*pow(int(expr.q),-1,prime)%prime
            if expr in env:
                return env[expr]%prime
            if expr.is_Add:
                return sum(ev(a) for a in expr.args)%prime
            if expr.is_Mul:
                v=1
                for a in expr.args:
                    v=v*ev(a)%prime
                return v
            if expr.is_Pow and expr.exp.is_Integer:
                return pow(ev(expr.base),int(expr.exp),prime)
            raise ValueError("unsupported modular coefficient: "+str(expr)[:100])
        return ev

    def residue(self,value,point):
        p,*xs=point
        def poly(q):
            total=0
            for powers,c in q.terms():
                term=int(c.numerator)*pow(int(c.denominator),-1,p)%p
                for x,n in zip(xs,powers):
                    term=term*pow(x,n,p)%p
                total+=term
            return total%p
        return poly(value.numer)*pow(poly(value.denom),-1,p)%p

    def check(self,value,residues):
        require([self.residue(value,p) for p in self.points]==list(residues),
                "independent modular source mismatch")


def validate_job(job):
    masters=set(job.masters)
    require(len(masters)==len(job.masters)>0 and job.native_count>0
            and bool(job.diagram) and bool(job.family) and bool(job.basis_id),"invalid job scope")
    require(set(job.raw)==set(job.expected_targets) and bool(job.raw),"canonical target mismatch")
    require(not (masters & set(job.rules) or masters & job.zeros or set(job.rules)&job.zeros),
            "contradictory reduction graph")
    width=len(job.masters[0])
    keys=masters|set(job.raw)|set(job.rules)|set(job.zeros)
    for terms in job.rules.values():
        require(bool(terms),"empty reduction rule; use explicit zero")
        keys.update(k for _,k in terms)
    require(all(isinstance(k,tuple) and len(k)==width and all(type(x) is int for x in k)
                for k in keys),"bad integral coordinate")
    require(all(terms for terms in job.raw.values()),"empty native bridge group")
    expressions=[x for terms in job.raw.values() for pair in terms for x in pair]
    expressions.extend(x for terms in job.rules.values() for x,_ in terms)
    require(all((isinstance(x,sp.Expr) or type(x) is int) and not sp.sympify(x).has(sp.Float)
                and sp.sympify(x).free_symbols <= {sp.Symbol(n) for n in job.symbols}
                for x in expressions),"invalid coefficient type or symbol")
    require((set(job.raw)|{k for terms in job.rules.values() for _,k in terms})
            <= masters|set(job.rules)|set(job.zeros),"missing graph target")
    return masters


def resolver(masters,rules,zeros,convert,add,multiply,one,zero):
    """Recursive reduction in the specified coefficient algebra."""
    active=set()

    @lru_cache(maxsize=None)
    def get(key):
        if key in masters:
            return {key:one}
        if key in zeros:
            return {}
        require(key in rules and key not in active,"missing/cyclic graph target")
        active.add(key)
        try:
            result={}
            for coeff,child in rules[key]:
                v=convert(coeff)
                for m,w in get(child).items():
                    result[m]=add(result.get(m,zero),multiply(v,w))
            return result
        finally:
            active.remove(key)
    return get


def source_paths(masters,rules,zeros):
    """Separate traversal for the exact polynomial identity audit."""
    active=set()

    @lru_cache(maxsize=None)
    def get(key):
        if key in masters:
            return ((key,()),)
        if key in zeros:
            return ()
        require(key in rules and key not in active,"missing/cyclic source path")
        active.add(key)
        try:
            return tuple((m,(coeff,)+factors) for coeff,child in rules[key]
                         for m,factors in get(child))
        finally:
            active.remove(key)
    return get


def graph_digest(job):
    """Bind actual adapted expressions, not merely a caller-supplied label."""
    h=hashlib.sha256()
    def put(x):
        h.update(json.dumps(x,separators=(",",":"),ensure_ascii=True).encode())
        h.update(b"\n")
    for key,terms in sorted(job.raw.items()):
        put(["bridge",key,[[sp.sstr(a),sp.sstr(b)] for a,b in terms]])
    for key,terms in sorted(job.rules.items()):
        put(["rule",key,[[sp.sstr(a),k] for a,k in terms]])
    for key in sorted(job.zeros):
        put(["zero",key])
    return h.hexdigest()


def checkpoint(path, identity, field, residues, compute):
    if path.exists():
        obj=json.loads(path.read_bytes())
        require(obj["identity"]==identity and obj["residues"]==list(residues)
                and obj["sha256"]==digest(obj["value"]),"checkpoint identity/digest mismatch")
        value=field.decode(obj["value"])
        field.check(value,residues)
        return value,True
    value=compute()
    field.check(value,residues)
    obj=field.encode(value)
    atomic_json(path,{"identity":identity,"residues":list(residues),"value":obj,"sha256":digest(obj)})
    return value,False


def clear_and_compare(field, terms, claimed):
    """Verify source polynomial identity without rational addition."""
    groups={}
    count=0
    for n,d in terms:
        require(bool(d),"source denominator zero")
        count+=1
        if n:
            groups[d]=groups.get(d,field.ring.zero)+n
    groups={d:n for d,n in groups.items() if n}
    common=field.ring.one
    for d in sorted(groups,key=lambda x:(len(x),max(sum(k) for k in x))):
        if common.rem(d):
            common=common.lcm(d)
    source_n=field.ring.zero
    for d,n in groups.items():
        source_n+=n*common.exquo(d)
    lhs=source_n*claimed.denom
    rhs=claimed.numer*common
    require(lhs==rhs,"independent exact denominator-cleared identity mismatch")
    def pd(poly):
        return digest([[list(k),str(v)] for k,v in poly.terms()])
    return {"raw_terms":count,"denominator_groups":len(groups),
            "common_denominator_terms":len(common),"source_numerator_terms":len(source_n),
            "common_denominator_sha256":pd(common),"source_numerator_sha256":pd(source_n),
            "cross_product_sha256":pd(lhs),"exact_equal":True}


def run(job,output,*,reference=None,chunk_size=32,progress=print,verify_inputs=None):
    """Synthesize, independently audit, optionally compare registered reference.

    All outputs are candidate/regression evidence only. No registry changes.
    """
    masters=validate_job(job)
    require(type(chunk_size) is int and chunk_size>0,"invalid chunk size")
    field=ExactField(job.symbols,job.points)
    if reference is not None:
        require(len(reference)==len(job.masters),"reference count mismatch")
        for i,(row,key) in enumerate(zip(reference,job.masters),1):
            require(row["master_number"]==i and tuple(row["indices"])==key,"reference master mismatch")
    def log(tag, payload):
        if progress is not None:
            progress(tag+" "+json.dumps(payload))
    log("COMMON_COEFFICIENT_BINDING",{"diagram":job.diagram,"family":job.family,
        "native":job.native_count,"targets":len(job.raw),"masters":len(masters)})
    signature={"diagram":job.diagram,"family":job.family,"basis_id":job.basis_id,
               "masters":[list(k) for k in job.masters],"symbols":job.symbols,"points":job.points,
               "native_count":job.native_count,"graph_sha256":graph_digest(job),
               "bindings":job.bindings,"reference_sha256":digest(reference) if reference is not None else None,
               "chunk_size":chunk_size,"code_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "sympy":sp.__version__,"ground_types":GROUND_TYPES,"python":sys.version}
    fp=digest(signature)
    out=Path(output)/job.diagram/fp
    out.mkdir(parents=True,exist_ok=True)
    log("COMMON_COEFFICIENT_START",{"fingerprint":fp,"checkpoint":str(out)})
    # Independently evaluate raw factors and recursive graph at each field point.
    numeric=[]
    for point in field.points:
        p=point[0]; ev=field.evaluator(point)
        get=resolver(masters,job.rules,job.zeros,ev,lambda a,b:(a+b)%p,
                     lambda a,b:a*b%p,1,0)
        mod={}
        for key,terms in sorted(job.raw.items()):
            a=sum(ev(x)*ev(y) for x,y in terms)%p
            mod[key]={m:a*v%p for m,v in get(key).items()}
        numeric.append(mod)
        log("COMMON_COEFFICIENT_POINT_READY",{"point":point})
    del get,ev
    # Symbolic graph traversal groups by target for synthesis, independently of
    # path expansion + polynomial denominator clearing used below for audit.
    get=resolver(masters,job.rules,job.zeros,sp.sympify,lambda a,b:a+b,lambda a,b:a*b,
                 sp.Integer(1),sp.Integer(0))
    grouped=defaultdict(list)
    for key in sorted(job.raw):
        for master,coeff in sorted(get(key).items()):
            require(master in masters,"nonbasis terminal")
            grouped[master].append((key,coeff))
    for mod in numeric:
        for key,coeffs in mod.items():
            require(all(not v or m in get(key) for m,v in coeffs.items()),"numeric/exact support mismatch")
    del get
    log("COMMON_COEFFICIENT_GRAPH_READY",{"target_master_pairs":sum(map(len,grouped.values()))})

    @lru_cache(maxsize=1024)
    def amplitude(key):
        return field.pairwise_sum(field.exact(a)*field.exact(b) for a,b in job.raw[key])

    rows=[]
    for i,key in enumerate(job.masters,1):
        parts=grouped.get(key,[])
        chunks=[]
        for start in range(0,len(parts),chunk_size):
            group=parts[start:start+chunk_size]
            residues=[sum(mod[t].get(key,0) for t,_ in group)%p[0]
                      for mod,p in zip(numeric,field.points)]
            ident={"fingerprint":fp,"master":i,"indices":list(key),"start":start,
                   "targets":[list(t) for t,_ in group]}
            t0=time.monotonic()
            v,resumed=checkpoint(out/f"m{i:04}_chunk{start:06}.json",ident,field,residues,
                lambda:field.pairwise_sum(amplitude(t)*field.exact(r) for t,r in group))
            chunks.append(v)
            log("COMMON_COEFFICIENT_CHUNK",{"master":i,"start":start,"total":len(parts),
                "resumed":resumed,"elapsed_s":round(time.monotonic()-t0,3)})
        residues=[sum(mod[t].get(key,0) for t in job.raw)%p[0] for mod,p in zip(numeric,field.points)]
        ident={"fingerprint":fp,"master":i,"indices":list(key),"final":True}
        v,resumed=checkpoint(out/f"m{i:04}_final.json",ident,field,residues,
                             lambda:field.pairwise_sum(chunks))
        if reference is not None:
            require(v==field.decode(reference[i-1]["rational"]),"registered exact reference mismatch")
        rows.append({"master_number":i,"indices":list(key),"nonzero":bool(v),
                     "target_master_pairs":len(parts),"modular_residues":residues,"rational":field.encode(v)})
        log("COMMON_COEFFICIENT_MASTER",{"done":i,"total":len(masters),"resumed":resumed,
              "reference_matched":reference is not None})
    del grouped,numeric
    amplitude.cache_clear()
    # Independently reconstruct products of original source factors along each
    # graph path. Use a distinct polynomial LCM + cross-product algorithm.
    paths=source_paths(masters,job.rules,job.zeros)
    by_master=defaultdict(list)
    for target in sorted(job.raw):
        for m,factors in paths(target):
            by_master[m].append((target,factors))
    del paths

    @lru_cache(maxsize=8192)
    def primitive(expr):
        v=field.exact(expr)
        return v.numer,v.denom

    def product(factors):
        n,d=field.ring.one,field.ring.one
        for factor in factors:
            a,b=primitive(factor);n=n*a;d=d*b
        return n,d

    audits=[]
    for i,(key,row) in enumerate(zip(job.masters,rows),1):
        items=by_master.get(key,[])
        def terms():
            for target,factors in items:
                rn,rd=product(factors)
                for a,b in job.raw[target]:
                    an,ad=product((a,b))
                    yield an*rn,ad*rd
        ident={"fingerprint":fp,"master_number":i,"indices":list(key),
               "claim_sha256":digest(row["rational"])}
        path=out/f"audit_{i:04}.json"
        t0=time.monotonic()
        if path.exists():
            old=json.loads(path.read_bytes())
            require(old["identity"]==ident and old["sha256"]==digest(old["result"])
                    and old["result"]["exact_equal"] is True,"independent audit receipt mismatch")
            result=old["result"];resumed=True
        else:
            result=clear_and_compare(field,terms(),field.decode(row["rational"]))
            atomic_json(path,{"identity":ident,"result":result,"sha256":digest(result)})
            resumed=False
        require(result["raw_terms"]==sum(len(job.raw[t]) for t,_ in items),"audit term count mismatch")
        audits.append({**ident,**result})
        log("COMMON_COEFFICIENT_AUDIT",{"done":i,"total":len(masters),"resumed":resumed,
             "elapsed_s":round(time.monotonic()-t0,3),"exact_equal":True})
    primitive.cache_clear()
    status=("COMMON_EXACT_COEFFICIENT_REGRESSION_PASS" if reference is not None
            else "COMMON_EXACT_COEFFICIENT_AUDITED_PENDING_ARCHIVE")
    report={"status":status,"signature":signature,"fingerprint":fp,"diagram":job.diagram,
            "family":job.family,"basis_id":job.basis_id,"coefficients":rows,"independent_audits":audits,
            "coefficient_count":len(rows),"nonzero_count":sum(r["nonzero"] for r in rows),
            "exact_matches":len(audits),"reference_matches":len(rows) if reference is not None else None,
            "shared_source_parsers_and_bridge":True,"independent_ibp_identity_proof":False,
            "registry_promoted":False,"overall_physical_prefactor":None}
    if verify_inputs is not None:
        verify_inputs()
    dest=out/"coefficient_report.json"
    atomic_json(dest,report)
    log(status,{"diagram":job.diagram,"coefficients":len(rows),"exact_matches":len(audits),
                "reference_matches":report["reference_matches"],"report":str(dest),
                "sha256":hashlib.sha256(dest.read_bytes()).hexdigest()})
    return report
