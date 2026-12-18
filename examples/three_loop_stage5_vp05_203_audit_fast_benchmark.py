"""Read-only experiment: direct polynomial decode and grouped exact products."""
import ast
from functools import lru_cache
import time
from examples import three_loop_stage5_vp05_203_independent_audit as m
from examples import three_loop_stage5_vp05_203_audit_profile as baseline

R=m.F.field.ring
G=dict(zip(("d","z"),R.gens))

class Unsupported(ValueError):pass

def polynomial(node):
    if isinstance(node,ast.Constant) and type(node.value) is int:
        return R(node.value)
    if isinstance(node,ast.Name) and node.id in G:return G[node.id]
    if isinstance(node,ast.UnaryOp):
        v=polynomial(node.operand)
        if isinstance(node.op,ast.USub):return -v
        if isinstance(node.op,ast.UAdd):return v
    if isinstance(node,ast.BinOp):
        op=node.op
        if isinstance(op,ast.Pow):
            if not isinstance(node.right,ast.Constant) or type(node.right.value) is not int or node.right.value<0:
                raise Unsupported("non-polynomial power")
            return polynomial(node.left)**node.right.value
        a=polynomial(node.left);b=polynomial(node.right)
        if isinstance(op,ast.Add):return a+b
        if isinstance(op,ast.Sub):return a-b
        if isinstance(op,ast.Mult):return a*b
        if isinstance(op,ast.Div):
            if len(b)==1 and (0,0) in b:return a.quo_ground(b[(0,0)])
    raise Unsupported("not a polynomial expression")

def direct_parse(text):
    """Use exact polynomial construction; unsupported rational syntax falls back."""
    try:
        n=ast.parse(text.strip().replace("^","**"),mode="eval").body
        if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Div):
            return m.F.field.new(polynomial(n.left),polynomial(n.right))
        return m.F.field.new(polynomial(n))
    except (Unsupported,SyntaxError,RecursionError):
        return m.parse(text)

def add_product(groups,a,b):
    # Products are accumulated by identical polynomial denominator before GCD.
    den=a.denom*b.denom;num=a.numer*b.numer
    q=groups.get(den,R.zero)+num
    if q:groups[den]=q
    else:groups.pop(den,None)

def sum_groups(groups):
    # Normalize groups once, then balanced exact addition.
    level=[m.F.field.new(n,d) for d,n in groups.items() if n]
    while len(level)>1:
        level=[level[i]+level[i+1] if i+1<len(level) else level[i] for i in range(0,len(level),2)]
    return level[0] if level else m.F.zero

def fast_decode(rows):
    result={tuple(k):direct_parse(c) for k,c in rows}
    m.require(len(result)==len(rows) and all(result.values()),"Fast decode inventory")
    return result

def fast_profile_row(k,piv,read,progress=lambda **x:None):
    stats={"algorithm":"direct_polynomial_grouped_sum","input_decode_s":0.0,"dependency_read_s":0.0,
           "dependency_decode_s":0.0,"arithmetic_s":0.0,"group_build_s":0.0,"group_sum_s":0.0,
           "encode_s":0.0,"dependency_reads":0,"coefficient_updates":0,"denominator_groups":0}
    @lru_cache(maxsize=64)
    def normal(h):
        if h not in piv:return {h:m.F.one}
        t=time.monotonic();r=read(h);stats["dependency_read_s"]+=time.monotonic()-t
        stats["dependency_reads"]+=1
        t=time.monotonic();q=fast_decode(r);stats["dependency_decode_s"]+=time.monotonic()-t
        return q
    t=time.monotonic();row=fast_decode(list(piv[k].items()));stats["input_decode_s"]=time.monotonic()-t
    m.require(row.get(k)==m.F.one,"Pivot unit")
    groups={};last=time.monotonic()
    for h,v in row.items():
        if h==k:continue
        dep=normal(h);t=time.monotonic()
        for q,c in dep.items():add_product(groups.setdefault(q,{}),-v,c)
        dt=time.monotonic()-t;stats["group_build_s"]+=dt;stats["arithmetic_s"]+=dt
        stats["coefficient_updates"]+=len(dep)
        if time.monotonic()-last>=30:
            progress(stage="group_build",**stats,output_terms=len(groups));last=time.monotonic()
    stats["denominator_groups"]=sum(map(len,groups.values()))
    out={}
    for q,grp in groups.items():
        t=time.monotonic();v=sum_groups(grp);dt=time.monotonic()-t
        stats["group_sum_s"]+=dt;stats["arithmetic_s"]+=dt
        if v:out[q]=v
        if time.monotonic()-last>=30:
            progress(stage="group_sum",**stats,output_terms=len(out));last=time.monotonic()
    t=time.monotonic();encoded=m.encode(out);stats["encode_s"]=time.monotonic()-t
    # Compare with old canonical parser, not optimized decoder.
    t=time.monotonic();expected=m.decode(read(k));m.require(out==expected,"Fast result differs from saved exact row")
    stats["reference_check_s"]=time.monotonic()-t
    return stats,encoded

if __name__=="__main__":
    baseline.profile_row=fast_profile_row
    baseline.run()
