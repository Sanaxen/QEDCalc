"""Exact independent-loop tensor reduction for small VP05 subsectors.

Normalized m²=p²=1, p.q=-z/2, q²=z. Each independent massive
tadpole is normalized to J1; B denotes the two-mass q bubble relative
to J1. Output coefficients on the audited scalar candidates 73,78.
The caller must check the canonical denominator spec and manifest.
"""
import functools
import itertools
import math
import sympy as sp

d,z,B=sp.symbols("d z B")
M73=(1,0,0,1,0,0,1,0,0,0,0,0)
M78=(0,1,1,1,0,0,1,0,0,0,0,0)
MOM=sp.symbols("k l r p q")
PAIRS=tuple((i,j) for i in range(3) for j in range(i,5))
X=sp.symbols("x:12")
DOT=dict(zip(PAIRS,X));DOT.update({(3,3):sp.S.One,(3,4):-z/2,(4,4):z})
MAX_DEGREE=6
def dot(i,j):return DOT[tuple(sorted((i,j)))]
def sector(k):return sum(1<<i for i,v in enumerate(k) if v>0)
def req(ok,msg):
    if not ok:raise RuntimeError(msg)

@functools.lru_cache(None)
def specs():
    from three_loop.master_basis_api import _raw_specs_and_auxiliaries,_vector_to_kira,_aux_name_to_momentum
    graph=dict(id="VP05",family="vp1_insert",external_vertex=3,open_vertices=5,
        photon_edges=[dict(label="k",a=1,b=4),dict(label="l",a=2,b=5)],insert_on="k")
    raw,_,aux=_raw_specs_and_auxiliaries(graph)
    out=tuple((_vector_to_kira(vec),"m2" if massive else "0") for massive,vec in raw)+tuple((_aux_name_to_momentum(a),"0") for a in aux)
    req(len(out)==12,"VP05 coordinates")
    return out

def canonical_vectors():
    rows=[]
    for mom,mass in specs():
        e=sp.sympify(mom,locals=dict(zip(map(str,MOM),MOM)))
        rows.append(tuple(e.coeff(x) for x in MOM))
    return sp.Matrix(rows),tuple(int(m=="m2") for _,m in specs())

def quadratic(v):
    return sp.expand(sum(v[i]*v[j]*dot(i,j) for i in range(5) for j in range(5)))

@functools.lru_cache(None)
def classify(sec):
    V,m=canonical_vectors();active=[i for i in range(12) if sec&(1<<i)]
    L=V[active,:3]
    if L.rank()<3:return dict(zero=True,reason="free_loop")
    # A massless line whose loop direction occurs nowhere else is an
    # independent scaleless tadpole even if the rest is not factorized.
    for i in active:
        if m[i] or V[[j for j in active if j!=i],:3].rank()!=2:continue
        return dict(zero=True,reason="massless_leaf",line=i)
    for ids in itertools.combinations(active,3):
        A=V[list(ids),:3]
        if abs(A.det())!=1:continue
        C=V[:,:3]*A.inv()
        E=V[:,3:]-C*V[list(ids),3:]
        groups=[[] for _ in range(3)]
        if any(sum(v!=0 for v in C[i,:])!=1 or sum(abs(v) for v in C[i,:])!=1 for i in active):continue
        for i in active:
            j=next(j for j in range(3) if C[i,j]);groups[j].append(i)
        if sorted(map(len,groups)) not in ([1,1,1],[1,1,2]):continue
        # Reorder the basis so one-loop bubble uses index 0, and its first
        # denominator is massive in the mixed mass case.
        groups.sort(key=lambda g:-len(g))
        ids=tuple(next(i for i in g if m[i]) if any(m[i] for i in g) else g[0] for g in groups)
        A=V[list(ids),:3]
        if abs(A.det())!=1:continue
        C=V[:,:3]*A.inv();E=V[:,3:]-C*V[list(ids),3:]
        req(all(sum(v!=0 for v in C[i,:])==1 for i in active),"Separated lines")
        groups=[[i for i in active if C[i,j]] for j in range(3)]
        polys=tuple(quadratic(list(C[i,:])+list(E[i,:]))-m[i] for i in range(12))
        for j,i in enumerate(ids):req(polys[i]==dot(j,j)-m[i],"Basis denominator")
        if len(groups[0])==1:return dict(zero=False,groups=groups,ids=ids,polys=polys)
        other=next(i for i in groups[0] if i!=ids[0]);q=tuple(C[other,0]*v for v in E[other,:])
        q2=sp.expand(q[0]**2-q[0]*q[1]*z+q[1]**2*z)
        if not ((m[ids[0]],m[other],q2)==(1,1,z) or (m[ids[0]],m[other],q2)==(1,0,1)):
            return None
        return dict(zero=False,groups=groups,ids=ids,polys=polys,other=other,Q=q,Q2=q2,m2=m[other])
    return None

@functools.lru_cache(None)
def tad_radial(a,r):
    return sp.cancel(sum(math.comb(r,j)*sp.prod((d/2-k)/k for k in range(1,a-j))
        for j in range(r+1) if a-j>=1))

def pairs(items):
    if not items:yield ();return
    for j in range(1,len(items)):
        for rest in pairs(items[1:j]+items[j+1:]):yield ((items[0],items[j]),)+rest

@functools.lru_cache(None)
def tad_monomial(loop,mon,a):
    radial=0;other=[];rest=sp.S.One
    for (i,j),power in zip(PAIRS,mon):
        if i==j==loop:radial=power
        elif loop in (i,j):other.extend([j if i==loop else i]*power)
        else:rest*=dot(i,j)**power
    if len(other)%2:return sp.S.Zero
    n=len(other)//2
    angular=sum(sp.prod(dot(i,j) for i,j in pairing) for pairing in pairs(tuple(other)))
    return rest*angular*tad_radial(a,radial+n)/sp.prod(d+2*k for k in range(n))

def tad_poly(poly,loop,a):
    return sp.expand(sum(c*tad_monomial(loop,mon,a) for mon,c in sp.Poly(poly,*X).terms()))

@functools.lru_cache(None)
def boundary(a,b,m2,q2):
    if a<=0 and b<=0:return sp.S.Zero
    # Positive denominator: shift to its momentum; opposing denominator
    # becomes v² +/-2v.Q + Q² - m_other². Odd angular powers vanish.
    if a>0:power,rank,mass,other=a,-b,1,m2
    else:power,rank,mass,other=b,-a,m2,1
    if not mass:return sp.S.Zero
    u,v=sp.symbols("u v")
    poly=sp.Poly((u+2*v+q2-other)**rank,u,v)
    return sp.cancel(sum(c*tad_radial(power,i+j//2)*q2**(j//2)*sp.factorial2(j-1)/
        sp.prod(d+2*k for k in range(j//2)) for (i,j),c in poly.terms() if j%2==0))

@functools.lru_cache(None)
def bubble(a,b,m2,q2):
    if a<=0 or b<=0:return boundary(a,b,m2,q2)
    if m2==0:
        req(q2==1,"Mixed on-shell bubble")
        return sp.cancel(a*bubble(a+1,b-1,m2,q2)/(d-a-2*b))
    if a==b==1:return B
    x,y=(a-1,b) if a>1 else (a,b-1)
    base=bubble(x,y,m2,q2)
    r1=(d-2*x-y)*base-y*bubble(x-1,y+1,m2,q2)
    r2=(d-x-2*y)*base-x*bubble(x+1,y-1,m2,q2)
    C=1+m2-q2;det=x*y*(4*m2-C*C)
    return sp.cancel((2*y*m2*r1-y*C*r2)/det if a>1 else (2*x*r2-x*C*r1)/det)

def bubble_tensor(poly,a,b,Q,q2,m2):
    # dot(u,Q)=v; transverse R formed from p or q, whichever is
    # independent. Reduce tensor moments in the (d-1) subspace.
    R=(1,0) if Q[1]!=0 else (0,1)
    gram=sp.Matrix([[1,-z/2],[-z/2,z]])
    q=sp.Matrix(Q);r=sp.Matrix(R)
    rq=(r.T*gram*q)[0]/q2;rp=r-rq*q
    R2=sp.cancel((rp.T*gram*rp)[0])
    u,v,w=sp.symbols("u v w")
    coords=sp.Matrix([list(Q),list(rp)])
    vp,vq=coords.inv()*sp.Matrix([v,w])
    pp=sp.Poly(sp.expand(poly.subs({dot(0,0):u,dot(0,3):vp,dot(0,4):vq},simultaneous=True)),w)
    req(not any(c.has(*X) for _,c in pp.terms()),"Remaining spectator dots")
    expr=sp.cancel(sum(c*(u-v*v/q2)**(n//2)*R2**(n//2)*sp.factorial2(n-1)/
        sp.prod(d-1+2*k for k in range(n//2)) for (n,),c in pp.terms() if n%2==0))
    y1,y2=sp.symbols("y1 y2")
    terms=sp.Poly(sp.expand(expr.subs({u:y1+1,v:(y2-y1+m2-1-q2)/2},simultaneous=True)),y1,y2)
    return sp.cancel(sum(c*bubble(a-i,b-j,m2,q2) for (i,j),c in terms.terms()))

@functools.lru_cache(maxsize=4096)
def reduce(key):
    cfg=classify(sector(key))
    if cfg is None:return None
    if cfg["zero"]:return {}
    if sum(max(-v,0) for v in key)>MAX_DEGREE:return None
    poly=sp.prod(cfg["polys"][i]**(-v) for i,v in enumerate(key) if v<0)
    ids=cfg["ids"]
    for j in (2,1):poly=tad_poly(poly,j,key[ids[j]])
    if "other" not in cfg:
        ans=tad_poly(poly,0,key[ids[0]])
    else:
        ans=bubble_tensor(poly,key[ids[0]],key[cfg["other"]],cfg["Q"],cfg["Q2"],cfg["m2"])
    ans=sp.Poly(sp.cancel(ans),B)
    req(ans.degree()<=1 and not any(c.has(*X) for c in ans.all_coeffs()),"Analytic master scope")
    return {k:sp.cancel(c) for k,c in ((M73,ans.nth(0)),(M78,ans.nth(1))) if c}

@functools.lru_cache(None)
def independent_kernel():
    """Direct derivative of physical+ISP quadratics in all 12 coordinates."""
    V,m=canonical_vectors()
    polys=sp.Matrix([quadratic(list(V[i,:]))-m[i] for i in range(12)])
    A=polys.jacobian(X);req(A.det()!=0,"Independent coordinate Jacobian")
    Y=sp.symbols("Y:12")
    inv=dict(zip(X,A.inv()*(sp.Matrix(Y)-(polys-A*sp.Matrix(X)))))
    result={}
    for i in range(3):
        for j in range(5):
            rows=[]
            for h in range(12):
                e=sp.expand((2*V[h,i]*sum(V[h,l]*dot(l,j) for l in range(5))).subs(inv,simultaneous=True))
                poly=sp.Poly(e,*Y);req(poly.total_degree()<=1,"Affine derivative")
                rows.append(poly.terms())
            result[i,j]=rows
    return result

def independent_row(seed,ij):
    out={}
    def add(k,c):
        out[k]=sp.expand(out.get(k,0)+c)
        if not out[k]:out.pop(k,None)
    if ij[0]==ij[1]:add(seed,d)
    for i,terms in enumerate(independent_kernel()[ij]):
        if not seed[i]:continue
        for powers,c in terms:
            k=tuple(v+(i==h)-powers[h] for h,v in enumerate(seed))
            add(k,-seed[i]*c)
    return out

def verify_ibp(seed,ij):
    row=independent_row(seed,ij);out={}
    for k,c in row.items():
        r=reduce(k)
        if r is None:return False
        for j,v in r.items():out[j]=out.get(j,0)+c*v
    req(all(sp.cancel(v)==0 for v in out.values()),"Exact independent IBP residual")
    return True
