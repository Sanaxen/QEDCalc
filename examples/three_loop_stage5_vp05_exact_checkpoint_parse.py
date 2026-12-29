"""Iterative decoder for expanded QQ(d,z) text emitted by canonical_row.

Never compile a huge symbolic expression or use eval. The checkpoint's
single-index weights are handed to the native FLINT adapter as exact sparse
numerator/denominator polynomials; the original solver replays all equations.
"""
import re
from examples.three_loop_stage5_vp05_203_independent_audit import F,decode as old_decode,require
from sympy import QQ

R=F.field.ring
VAR=re.compile(r"([dz])(?:\*\*(\d+))?\Z")
INTEGER=re.compile(r"\d+\Z")
FACTOR_SPLIT=re.compile(r"(?<!\*)\*(?!\*)")

def outer(s):
    sign=1
    while s:
        # A leading sign applies to an entire parenthesized expression
        # only when the matching close is the very last character.
        i=1 if s[0] in "+-" else 0
        if i>=len(s) or s[i]!="(" or s[-1]!=")":break
        depth=0;end=None
        for j in range(i,len(s)):
            if s[j]=="(":depth+=1
            elif s[j]==")":
                depth-=1
                if depth==0:end=j;break
        if end!=len(s)-1:break
        if i and s[0]=="-":sign=-sign
        s=s[i+1:-1]
    require(bool(s),"Empty polynomial")
    return sign,s

def positions(s,chars):
    out=[];depth=0
    for i,c in enumerate(s):
        if c=="(":depth+=1
        elif c==")":
            depth-=1;require(depth>=0,"Unbalanced polynomial")
        elif depth==0 and c in chars and i!=0:out.append(i)
    require(depth==0,"Unbalanced polynomial")
    return out

def polynomial(text):
    sign,s=outer(text)
    cuts=[0]+positions(s,"+-")+[len(s)]
    data={}
    for start,end in zip(cuts,cuts[1:]):
        term=s[start:end];factor=sign
        if term[0] in "+-":
            if term[0]=="-":factor=-factor
            term=term[1:]
        chunks=term.split("/")
        require(len(chunks)<=2 and bool(chunks[0]) and (len(chunks)==1 or INTEGER.fullmatch(chunks[1])),"Not an expanded polynomial term")
        den=int(chunks[1]) if len(chunks)==2 else 1
        require(den>0,"Zero coefficient denominator")
        powers=[0,0]
        for v in FACTOR_SPLIT.split(chunks[0]):
            if INTEGER.fullmatch(v):factor*=int(v)
            else:
                m=VAR.fullmatch(v);require(m is not None,"Not an expanded monomial")
                powers[0 if m[1]=="d" else 1]+=int(m[2] or 1)
        k=tuple(powers);c=data.get(k,QQ.zero)+QQ(factor,den)
        if c:data[k]=c
        else:data.pop(k,None)
    return R.from_dict(data)

def pair(text):
    require(isinstance(text,str) and re.fullmatch(r"[0-9dz+*/^(). \r\n\t-]+",text),"Coefficient syntax")
    s=re.sub(r"\s+","",text).replace("^","**")
    # Strip only a whole enclosing parenthesis, not a numerator's sign.
    sign,s=outer(s)
    divs=positions(s,"/")
    adds=positions(s,"+-")
    if len(divs)==1 and not adds:
        i=divs[0];n=polynomial(s[:i]);d=polynomial(s[i+1:])
    else:n=polynomial(s);d=R.one
    require(bool(d),"Zero polynomial denominator")
    return sign*n,d

def decode(row):
    # Exact checkpoint weights have one-element index keys. They are
    # immediately passed to native(), whose input is the polynomial pair.
    # raw_new avoids redundant Python polynomial GCD on huge saved weights.
    # No field arithmetic is performed on these raw pairs before conversion.
    if row and all(len(k)==1 for k,c in row):
        out={}
        for k,c in row:
            n,d=pair(c);require(bool(n) and tuple(k) not in out,"Weight inventory")
            out[tuple(k)]=F.field.raw_new(n,d)
        return out
    out={}
    for k,c in row:
        if len(c)>4096:
            n,d=pair(c);v=F.field.new(n,d)
        else:v=old_decode([[k,c]])[tuple(k)]
        require(bool(v) and tuple(k) not in out,"Coefficient inventory")
        out[tuple(k)]=v
    return out

class WeightRows:
    """Single-use streaming items adapter for original native conversion."""
    def __init__(self,row):
        self.row=row
    def items(self):
        seen=set()
        for k,c in self.row:
            k=tuple(k);require(len(k)==1 and k not in seen,"Weight inventory")
            seen.add(k);n,d=pair(c);require(bool(n),"Zero weight")
            yield k,F.field.raw_new(n,d)

def resume_decode(row):
    # Original upper solver consumes checkpoint weights immediately with
    # a.native(v) for k,v in decode(payload["weights"]).items().
    # Avoid keeping thousands of large Python polynomial pairs at once.
    if row and all(len(k)==1 for k,c in row):
        return WeightRows(row)
    return decode(row)
