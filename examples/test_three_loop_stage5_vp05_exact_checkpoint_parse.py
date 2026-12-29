import unittest
from examples import three_loop_stage5_vp05_exact_checkpoint_parse as m
from examples.three_loop_stage5_vp05_203_independent_audit import parse,mod_value

class ParserTests(unittest.TestCase):
    def test_canonical_roundtrip(self):
        for t in ("d/2 + z/3","(d+1)/(2*z+3)","(d**2+z**2)/2","-d/2","2*d*z/(3*d+1)","-1/(d+z)","(d/2+z/3)/(d/4+1)","-d**2*z/3","-d+z","(-d+z)/(d-z+1)","-(d+z)/(2*d-1)","(d-z)","1","-2","d/z"):
            want=parse(t);s=str(m.F.to_sympy(want));n,d=m.pair(s)
            self.assertEqual(m.F.field.new(n,d),want,s)
    def test_very_large_expanded_polynomial(self):
        # 12,000 additive monomials, far beyond normal AST recursion depth.
        data={(i,j):m.QQ((-1)**(i+j)*(i+j+1)) for i in range(120) for j in range(100)}
        text="("+"".join(("+" if c>0 else "-")+str(abs(int(c)))+"*d**"+str(i)+"*z**"+str(j) for (i,j),c in data.items())+")/(d+z+1)"
        n,d=m.pair(text)
        self.assertEqual(n,m.R.from_dict(data));self.assertEqual(d,m.R.from_dict({(1,0):1,(0,1):1,(0,0):1}))
        out=m.decode([[[100],text]])
        self.assertEqual(out[(100,)].numer,n)
        self.assertEqual(out[(100,)].denom,d)
    def test_reject_malformed(self):
        for t in ("d+","1/(d-d)","d**-2","d+foo","d/(z+1)+1","(d","d//2"):
            with self.assertRaises((RuntimeError,ValueError,IndexError)):m.pair(t)
    def test_streaming_weights(self):
        rows=m.resume_decode([[[1],"d/2"],[[2],"z+1"]])
        self.assertIsInstance(rows,m.WeightRows)
        self.assertEqual({k:m.F.field.new(v.numer,v.denom) for k,v in rows.items()},{(1,):parse("d/2"),(2,):parse("z+1")})
        with self.assertRaises(RuntimeError):list(m.resume_decode([[[1],"1"],[[1],"2"]]).items())
    def test_weight_inventory(self):
        with self.assertRaises(RuntimeError):m.decode([[[1],"1"],[[1],"2"]])
        with self.assertRaises(RuntimeError):m.decode([[[1],"0"]])

if __name__=="__main__":unittest.main()
