"""Sparse exact transposed certificate solve. Modular pivots only choose a subsystem."""
from collections import defaultdict, deque
from examples.three_loop_stage5_vp05_203_independent_audit import require

def matching(equations):
    """Find a structural perfect matching by augmenting paths, without scipy."""
    owner={}; match={}
    for i,eq in enumerate(equations):
        pending=deque([i]); seen={i}; parent={}; end=None
        while pending and end is None:
            j=pending.popleft()
            for v in sorted(equations[j]):
                if v in parent:continue
                parent[v]=j
                if v not in owner:end=v;break
                k=owner[v]
                if k not in seen:seen.add(k);pending.append(k)
        require(end is not None,"No structural perfect matching")
        while True:
            j=parent[end];old=match.get(j);match[j]=end;owner[end]=j
            if old is None:break
            end=old
    return match

def blocks(equations,match):
    """SCCs in dependency-first order; iterative Kosaraju."""
    graph={match[i]:set(eq)-{match[i]} for i,eq in enumerate(equations)}
    rev={v:set() for v in graph}
    for v,edges in graph.items():
        for u in edges:rev[u].add(v)
    seen=set();order=[]
    for v in sorted(graph):
        if v in seen:continue
        seen.add(v);stack=[(v,iter(sorted(graph[v])))]
        while stack:
            u,it=stack[-1]
            k=next(it,None)
            if k is None:order.append(u);stack.pop()
            elif k not in seen:seen.add(k);stack.append((k,iter(sorted(graph[k]))))
    seen=set();components=[]
    for v in reversed(order):
        if v in seen:continue
        comp=[];todo=[v];seen.add(v)
        while todo:
            u=todo.pop();comp.append(u)
            for k in rev[u]-seen:seen.add(k);todo.append(k)
        components.append(sorted(comp))
    components.reverse()
    done=set()
    for comp in components:
        require(all(graph[v]<=done|set(comp) for v in comp),"SCC dependency order")
        done.update(comp)
    return components

def solve_block(a,equations,rhs,progress=lambda n:None):
    """Exact sparse Gaussian solve with Markowitz pivot choice, no sampled arithmetic."""
    rows={i:dict(r) for i,r in enumerate(equations)}
    b=dict(enumerate(rhs)); col=defaultdict(set); piv=[]
    zero=(a.one-a.one,a.one);one=(a.one,a.one)
    def neg(c):return (-c[0],c[1])
    def add(x,y):return a.add(x,y)
    for i,r in rows.items():
        for k in r:col[k].add(i)
    while rows:
        i=min(rows,key=lambda i:(len(rows[i]),i));r=rows.pop(i)
        require(r,"Singular exact block")
        k=min(r,key=lambda k:(len(col[k]),k));c=r[k];inv=(c[1],c[0])
        r={j:(one if j==k else a.multiply(v,inv)) for j,v in r.items()}
        t=a.multiply(b.pop(i),inv)
        for j in r:col[j].remove(i)
        for h in sorted(col[k]):
            row=rows[h];factor=neg(row.pop(k));b[h]=add(b[h],a.multiply(factor,t))
            for j,v in r.items():
                if j==k:continue
                q=add(row.get(j,zero),a.multiply(factor,v))
                if q[0]:row[j]=q;col[j].add(h)
                else:row.pop(j,None);col[j].discard(h)
        col.pop(k);piv.append((k,r,t))
        if len(piv)%25==0:progress(len(piv))
    weights={}
    for k,r,t in reversed(piv):
        for j,c in r.items():
            if j!=k:t=add(t,neg(a.multiply(c,weights[j])))
        weights[k]=t
    return weights
