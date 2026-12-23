"""Independent exact row certificate checks for the VP05 UV audit."""
import hashlib,json

def need(ok,message):
    if not ok:raise RuntimeError(message)

def equal_pair(a,b):
    return a[0]*b[1]==b[0]*a[1]

def subtract_pivot(ar,row,k,pivot,order,canon):
    # Audit arithmetic uses underlying exact multiply/add; normalize only
    # values retained in the working row, not both operands each time.
    need(k in row and k in pivot and pivot[k][0]==pivot[k][1],"Nonunit pivot")
    c=row.pop(k)
    neg=(-c[0],c[1])
    for h,v in pivot.items():
        if h==k:continue
        need(order(h)<order(k),"Nontriangular pivot")
        product=canon(ar,ar.multiply(neg,v))
        if h in row:
            x=row[h]
            q=ar.reduce(x[0]+product[0],x[1]) if x[1]==product[1] else ar.add(x,product)
        else:q=product
        if q[0]==0:row.pop(h,None)
        else:row[h]=canon(ar,q)

def verify_relation(row,expected,k,order):
    # No division/normalization of reconstructed row: check the original
    # residual = its nonzero leading coefficient * saved normalized pivot
    # via exact polynomial cross-products in QQ[d,z].
    need(row and max(row,key=order)==k and k in expected,"Leading key mismatch")
    need(expected[k][0]==expected[k][1] and set(row)==set(expected),"Pivot unit/support mismatch")
    c=row[k]
    for h,v in expected.items():
        need(equal_pair(row[h],(c[0]*v[0],c[1]*v[1])),"Exact coefficient mismatch "+str(h))

def reduce_rule(ar,target,rhs,pivot,masters,order,canon):
    row={target:(ar.one,ar.one)}
    for k,v in rhs.items():
        need(k in masters and v[0]!=0,"Rule support")
        row[k]=(-v[0],v[1])
    while row:
        k=max(row,key=order)
        need(k not in masters,"Nonzero rule remainder")
        p=pivot(k)
        need(p is not None,"Missing rule pivot")
        subtract_pivot(ar,row,k,p,order,canon)

def chain(previous,index,key,sha):
    return hashlib.sha256(json.dumps([previous,index,key,sha],separators=(",",":")).encode()).hexdigest()

def verify_prefix(records,keys,shas,initial):
    n=0;current=initial
    for i,key,sha,c in records:
        need(i==n and i<len(keys) and key==keys[i] and sha==shas[i],"Audit prefix/index mismatch")
        current=chain(current,i,key,sha)
        need(c==current,"Audit prefix digest mismatch")
        n+=1
    return n,current
