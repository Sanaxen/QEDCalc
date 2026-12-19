"""Unit-normalized QQ(d,z) rational pairs; experimental, no checkpoint writes."""
from examples.three_loop_stage5_vp05_203_independent_audit import require

def canonical(a,pair):
    """Divide both polynomials by denominator's lex-leading scalar.
    Polynomial gcd alone is insufficient to fix the QQ unit.
    """
    n,d=pair
    require(d!=0,"Zero denominator")
    if n==0:return (n,a.one)
    terms=d.to_dict()
    lc=terms[max(terms)]
    if lc==1:return pair
    scale=a.one*(1/lc)
    return n*scale,d*scale

def install(a):
    original_native=a.native
    original_multiply=a.multiply
    original_add=a.add
    def native(x):return canonical(a,original_native(x))
    def multiply(x,y):
        x=canonical(a,x);y=canonical(a,y)
        return canonical(a,original_multiply(x,y))
    def add(x,y):
        x=canonical(a,x);y=canonical(a,y)
        # Equal denominators occur often: no denominator product required.
        if x[1]==y[1]:
            return canonical(a,a.reduce(x[0]+y[0],x[1]))
        return canonical(a,original_add(x,y))
    a.native=native;a.multiply=multiply;a.add=add
    return a

def row_bits(row):
    maximum=0
    for pair in row.values():
        for poly in pair:
            for c in poly.to_dict().values():
                maximum=max(maximum,abs(int(c.numerator)).bit_length(),abs(int(c.denominator)).bit_length())
    return maximum
