"""Independent LP critical-ideal dimension pilot for VP05 sectors 202/203.

Reconstructed from the reviewed VP05 physical momenta, not from published
integral values. Exact QQ arithmetic at selected rational z, not a generic
QQ(z) proof, not a proof of independence of the selected master integrals.
See Lee/Pomeransky arXiv:1308.6676 section 4 (including symmetries).
Run: python -m examples.three_loop_stage5_vp05_202203_lp_critical_pilot 202 7
"""
import itertools
import sys
import time
from collections import deque
import sympy as s

def polynomials(sec):
    a,b,c,e,f,z=s.symbols("a b c e f z")
    # Parameters correspond to physical denominators 1,2,4,7,8.
    # Shift l_old=l+p, so their momenta are k-p-q,k+l-q,l,r,k+r.
    x=[a,b,c,e,f]
    L=s.Matrix([[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1]])
    E=s.Matrix([[-1,-1],[0,-1],[0,0],[0,0],[0,0]])
    W=s.diag(*x)
    Q=s.Matrix([[1,-z/2],[-z/2,z]])
    A=L.T*W*L
    B=L.T*W*E
    J=s.trace(E.T*W*E*Q)
    U=s.expand(A.det())
    F=s.expand(U*(sum(x)-J)+s.trace(B.T*A.adjugate()*B*Q))
    if sec==202:
        U=U.subs(a,0)
        F=F.subs(a,0)
        x=x[1:]
    elif sec!=203:
        raise ValueError("Sector must be 202 or 203")
    return x,z,U,F

def compute(sec,zz):
    x,z,U,F=polynomials(sec)
    generic=zz is None
    G=U+F if generic else (U+F).subs(z,zz)
    domain=s.QQ.frac_field(z) if generic else s.QQ
    t=s.Symbol("t")
    v=[t]+x
    st=time.monotonic()
    print("VP05_LP_GROEBNER_START",sec,str(zz),flush=True)
    gb=s.groebner([s.diff(G,y) for y in x]+[t*G-1],*v,order="grevlex",domain=domain)
    print("VP05_LP_GROEBNER_DONE",sec,len(gb.polys),round(time.monotonic()-st,3),flush=True)
    if not gb.is_zero_dimensional:
        raise RuntimeError("Nonzero-dimensional ideal (or unit ideal); review separately")
    lm=[p.LM(order=gb.order).exponents for p in gb.polys]
    zero=(0,)*len(v)
    seen={zero}
    queue=deque([zero])
    basis=[]
    while queue:
        m=queue.popleft()
        if any(all(i>=j for i,j in zip(m,l)) for l in lm):
            continue
        basis.append(m)
        for i in range(len(v)):
            h=tuple(k+(j==i) for j,k in enumerate(m))
            if h not in seen:
                seen.add(h)
                queue.append(h)
    basis.sort()
    if len(basis)>10000:raise RuntimeError("Unexpected quotient size")
    # Enumerate all parameter permutations preserving the unspecialized G.
    generic_poly=U+F
    perms=[p for p in itertools.permutations(x)
           if s.expand(generic_poly.xreplace(dict(zip(x,p)))-generic_poly)==0]
    polys=[s.prod(w**i for w,i in zip(v,m)) for m in basis]
    traces=[]
    differences=[]
    for perm in perms:
        trace=0
        for m,pol in zip(basis,polys):
            rem=gb.reduce(pol.xreplace(dict(zip(x,perm))))[1]
            rp=s.Poly(rem,*v,domain=domain)
            trace+=rp.coeff_monomial(m)
            diff=s.Poly(pol-rem,*v,domain=domain)
            differences.append([diff.coeff_monomial(k) for k in basis])
        traces.append(trace)
    # Reynolds projector trace equals dimension of the invariant subspace.
    # Independently check the equivalent difference-rank formula in LP sec.4.
    invariant=s.cancel(sum(traces)/len(perms))
    from sympy.polys.matrices import DomainMatrix
    difference_rank=DomainMatrix.from_Matrix(s.Matrix(differences)).convert_to(domain).rank()
    if invariant!=len(basis)-difference_rank:
        raise RuntimeError("Symmetry count disagreement")
    return {"sector":sec,"z":"generic" if generic is True else str(zz),"zero_dimensional":True,
            "groebner_basis_size":len(gb.polys),"quotient_dimension":len(basis),
            "symmetry_order":len(perms),"invariant_dimension":int(invariant),
            "difference_rank":difference_rank,"traces":[int(t) for t in traces],
            "elapsed_s":round(time.monotonic()-st,3)}

def main():
    if len(sys.argv)!=3:
        raise SystemExit("usage: module SECTOR Z (rational or generic)")
    import json
    print("VP05_LP_CRITICAL_PILOT",json.dumps(compute(int(sys.argv[1]),None if sys.argv[2]=="generic" else s.Rational(sys.argv[2]))),flush=True)

if __name__=="__main__":
    main()
