"""Exact Gaussian contraction combinatorics; radial normalization is separate."""
from functools import lru_cache
from operator import index

PAIRS=tuple((i,j) for i in range(5) for j in range(i,5))
INDEX={k:i for i,k in enumerate(PAIRS)}
LOOP_PAIRS=tuple(k for k in PAIRS if k[0]<3)

class Contractions:
    def __init__(self,guard=lambda:None):
        self.guard=guard
        self.states=0
        self.solve=lru_cache(maxsize=8192)(self._solve)
    def _solve(self,mon):
        self.states+=1
        if self.states%64==0:self.guard()
        # Integrate one Gaussian loop at a time. Store integer multiplicities
        # by powers of dimension and the three external scalar products.
        for i in range(3):
            diag=INDEX[i,i]
            incident=[(k,b if a==i else a) for k,(a,b) in enumerate(PAIRS)
                      if a!=b and i in (a,b) and mon[k]]
            cross=sum(mon[k] for k,j in incident)
            if cross%2:return ()
            if mon[diag]:
                m=list(mon);m[diag]-=1
                out={}
                scale=2*m[diag]+cross
                for key,c in self.solve(tuple(m)):
                    raised=(key[0]+1,*key[1:])
                    out[raised]=out.get(raised,0)+c
                    if scale:out[key]=out.get(key,0)+scale*c
                return tuple(sorted(out.items()))
            if incident:
                k,a=incident[0];m=list(mon);m[k]-=1
                out={}
                for l,b in incident:
                    mult=m[l]
                    if not mult:continue
                    child=m[:];child[l]-=1
                    child[INDEX[tuple(sorted((a,b)))]]+=1
                    for key,c in self.solve(tuple(child)):
                        out[key]=out.get(key,0)+mult*c
                return tuple(sorted(out.items()))
        return (((0,mon[INDEX[3,3]],mon[INDEX[3,4]],mon[INDEX[4,4]]),1),)

    def polynomial(self,pairs,mon):
        pairs=tuple(pairs)
        if len(pairs)!=len(mon) or len(set(pairs))!=len(pairs) or set(pairs) not in (set(PAIRS),set(LOOP_PAIRS)):
            raise ValueError("Contraction pair scope")
        try:
            values=tuple(index(x) for x in mon)
        except TypeError as exc:
            raise ValueError("Contraction exponent scope") from exc
        if any(x<0 for x in values) or any(isinstance(x,bool) for x in mon):
            raise ValueError("Contraction exponent scope")
        m=dict(zip(pairs,values))
        return self.solve(tuple(m.get(k,0) for k in PAIRS))
