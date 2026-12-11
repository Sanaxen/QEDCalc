"""Generate an exact Singular critical-ideal audit; no IBP or registry writes."""
import itertools
from pathlib import Path
import sympy as s
from examples.three_loop_stage5_vp05_202203_lp_critical_pilot import polynomials

def script(value=None):
    x,z,U,F=polynomials(203)
    G=U+F
    perms=[p for p in itertools.permutations(x) if s.expand(G.xreplace(dict(zip(x,p)))-G)==0]
    if len(perms)!=8:raise ValueError("Unexpected symmetry group")
    if value is not None:G=G.subs(z,value)
    ring="(0,z)" if value is None else "0"
    expr=str(s.expand(G)).replace("**","^")
    lines=[f"ring R={ring},(t,a,b,c,e,f),dp;",f"poly G={expr};",
           "ideal I=diff(G,a),diff(G,b),diff(G,c),diff(G,e),diff(G,f),t*G-1;",
           'print("VP05_LP_SINGULAR_START");',"option(redSB);","ideal B=std(I);",
           'print("VP05_LP_SINGULAR_DIM");',"print(dim(B));",
           'if (dim(B)!=0) { print("VP05_LP_INVALID_DIM"); quit; }',
           'print("VP05_LP_SINGULAR_VDIM");',"print(vdim(B));",
           "ideal K=kbase(B);","int n=size(K);","matrix A[n][n];","int i,j,h;","poly remp,tmp,mon;",
           "number total=0;","number tr;"]
    for index,perm in enumerate(perms):
        lines += ["map phi=R,t,"+",".join(map(str,perm))+";",
                  "tr=0;",
                  "for (i=1;i<=n;i++) {",
                  " mon=K[i];",
                  " remp=reduce(phi(mon),B);",
                  " for (j=1;j<=n;j++) {",
                  "  if (remp!=0) {",
                  "   tmp=remp;",
                  "   while (tmp!=0) {",
                  "    if (leadmonom(tmp)==K[j]) { A[j,i]=A[j,i]+leadcoef(tmp); if (i==j) { tr=tr+leadcoef(tmp); } }",
                  "    tmp=tmp-lead(tmp);",
                  "   }",
                  "  }",
                  " }",
                  "}",
                  'print("VP05_LP_TRACE");',"print(tr);","total=total+tr;","kill phi;"]
        if index==0:
            lines += ['if (tr!=n) { print("VP05_LP_INVALID_IDENTITY_TRACE"); quit; }']
    lines += ['if (total/8<=0) { print("VP05_LP_INVALID_INVARIANT"); quit; }','print("VP05_LP_INVARIANT_DIM");',"print(total/8);",
              "matrix C=A*A-8*A;","int bad=0;",
              "for (i=1;i<=n;i++) { for (j=1;j<=n;j++) { if (C[i,j]!=0) { bad=bad+1; } } }",
              'print("VP05_LP_PROJECTOR_NONZERO");',"print(bad);",
              'if (bad!=0) { print("VP05_LP_INVALID_PROJECTOR"); quit; }',
              'print("VP05_LP_SINGULAR_COMPLETE");',"quit;"]
    return "\n".join(lines)+"\n"

def main():
    root=Path("output/vp05_stage5_203_lp_singular_retry2")
    root.mkdir(parents=True,exist_ok=True)
    for label,value in (("7",7),("generic",None)):
        path=root/f"critical_{label}.sing"
        data=script(value)
        if path.exists() and path.read_text()!=data:raise RuntimeError("Existing script differs")
        if not path.exists():path.write_text(data)
        print("VP05_LP_SCRIPT",path,flush=True)
if __name__=="__main__":main()
