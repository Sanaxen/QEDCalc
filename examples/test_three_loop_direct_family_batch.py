"""Exact coordinate and safe reduction-reuse tests without host trace/Kira."""
import unittest
from unittest.mock import patch
import sympy as sp
from examples import three_loop_direct_family_batch as b


class DirectFamilyTests(unittest.TestCase):
    def test_q48_registered_coordinates(self):
        sig,d,topo,atoms,raw,reg,rules,mapped=b.context(b.ROOT,"Q48")
        self.assertEqual(sig["basis"]["basis_id"],"Q08_final12")
        self.assertEqual(sig["raw_to_registered"],[2,4,2,3,2,1,5,7,6])
        self.assertEqual(sig["seed"],[1,3,1,1,1,1,1,0,0,0,0,0])
        self.assertEqual(sig["physical_sign"],-1)
        self.assertTrue(all(sp.expand(x+reg[i-1])==0 for x,i in zip(mapped,sig["raw_to_registered"])))
        m2,m=sp.symbols("m2 m")
        field=b.core.ExactField(sig["symbols"],sig["points"])
        # Original Q48 first electron denominator maps to -P2.
        expr=raw[0].xreplace(rules).xreplace({m2:m**2})
        rows,seed,_,_=b.direct.map_numerator(expr,atoms,[x.xreplace({m2:m**2}) for x in mapped],
                          [x.xreplace({m2:m**2}) for x in reg],7,field)
        expected=list(seed);expected[1]-=1
        self.assertEqual(rows,[{"indices":expected,"rational":field.encode(field.exact(1))}])

    def test_q10_q50_signed_coordinates_and_numerator(self):
        expected={"Q10":[1,2,3,4,3,2,5,6,7],"Q50":[2,3,4,3,2,1,5,6,7]}
        for g,mapping in expected.items():
            with self.subTest(diagram=g):
                sig,d,topo,atoms,raw,reg,rules,mapped=b.context(b.ROOT,g)
                self.assertEqual(sig["basis"]["basis_id"],"Q10_final13")
                self.assertEqual(sig["raw_to_registered"],mapping)
                self.assertEqual(sig["seed"],[1,2,2,1,1,1,1,0,0,0,0,0])
                self.assertEqual(sig["physical_sign"],-1)
                self.assertTrue(all(sp.expand(x+reg[i-1])==0 for x,i in zip(mapped,mapping)))
                m2,m=sp.symbols("m2 m")
                mass={m2:m**2}
                field=b.core.ExactField(sig["symbols"],sig["points"])
                # Cancel one native denominator, including the reflection.
                expr=sp.expand(raw[0].xreplace(rules).xreplace(mass))
                rows,seed,_,_=b.direct.map_numerator(expr,atoms,[x.xreplace(mass) for x in mapped],
                          [x.xreplace(mass) for x in reg],d["physical_count"],field)
                result=list(seed);result[mapping[0]-1]-=1
                self.assertEqual(rows,[{"indices":result,"rational":field.encode(field.exact(1))}])
        _,d,topo,*_=b.context(b.ROOT,"Q50")
        tops={r["id"]:r for r in b.inv.read_json(b.ROOT/b.inv.TOPOLOGIES)["diagrams"]}
        with self.assertRaises(ValueError):
            b.transform(topo,tops["Q10"],d,{**b.PROFILES["Q50"],"reflection":False})

    def test_q07_q47_signed_coordinates_and_numerator(self):
        expected={"Q07":[1,2,3,4,3,5,6,7,8],"Q47":[5,3,4,3,2,1,7,6,8]}
        for g,mapping in expected.items():
            with self.subTest(diagram=g):
                sig,d,topo,atoms,raw,reg,rules,mapped=b.context(b.ROOT,g)
                self.assertEqual(sig["basis"]["basis_id"],"Q07_final30")
                self.assertEqual(sig["raw_to_registered"],mapping)
                self.assertEqual(sig["seed"],[1,1,2,1,1,1,1,1,0,0,0,0])
                self.assertEqual(sig["physical_sign"],-1)
                self.assertTrue(all(sp.expand(x+reg[i-1])==0 for x,i in zip(mapped,mapping)))
                self.assertEqual(abs(sp.linear_eq_to_matrix([rules[a] for a in atoms],atoms)[0].det()),1)
                m2,m=sp.symbols("m2 m");mass={m2:m**2}
                field=b.core.ExactField(sig["symbols"],sig["points"])
                for i in range(len(raw)):
                    expr=raw[i].xreplace(rules).xreplace(mass)
                    rows,seed,_,_=b.direct.map_numerator(expr,atoms,[x.xreplace(mass) for x in mapped],
                        [x.xreplace(mass) for x in reg],d["physical_count"],field)
                    result=list(seed);result[mapping[i]-1]-=1
                    self.assertEqual(rows,[{"indices":result,"rational":field.encode(field.exact(1))}])
        _,d,topo,*_=b.context(b.ROOT,"Q47")
        tops={r["id"]:r for r in b.inv.read_json(b.ROOT/b.inv.TOPOLOGIES)["diagrams"]}
        for bad in ({**b.PROFILES["Q47"],"reflection":False},
                    {**b.PROFILES["Q47"],"loop_map":dict(zip("klr","klr"))}):
            with self.assertRaises(ValueError):b.transform(topo,tops["Q07"],d,bad)

    def test_q22_q25_signed_coordinates_and_numerator(self):
        expected={"Q22":[1,2,3,4,5,4,6,7,8],"Q25":[4,5,4,3,2,1,7,8,6]}
        for g,mapping in expected.items():
            with self.subTest(diagram=g):
                sig,d,topo,atoms,raw,reg,rules,mapped=b.context(b.ROOT,g)
                self.assertEqual(sig["basis"]["basis_id"],"Q22_final30")
                self.assertEqual(sig["raw_to_registered"],mapping)
                self.assertEqual(sig["seed"],[1,1,1,2,1,1,1,1,0,0,0,0])
                self.assertEqual(sig["physical_sign"],-1)
                self.assertTrue(all(sp.expand(x+reg[i-1])==0 for x,i in zip(mapped,mapping)))
                self.assertEqual(abs(sp.linear_eq_to_matrix([rules[a] for a in atoms],atoms)[0].det()),1)
                m2,m=sp.symbols("m2 m");mass={m2:m**2}
                field=b.core.ExactField(sig["symbols"],sig["points"])
                for i in range(len(raw)):
                    expr=raw[i].xreplace(rules).xreplace(mass)
                    rows,seed,_,_=b.direct.map_numerator(expr,atoms,[x.xreplace(mass) for x in mapped],
                        [x.xreplace(mass) for x in reg],d["physical_count"],field)
                    result=list(seed);result[mapping[i]-1]-=1
                    self.assertEqual(rows,[{"indices":result,"rational":field.encode(field.exact(1))}])
        _,d,topo,*_=b.context(b.ROOT,"Q25")
        tops={r["id"]:r for r in b.inv.read_json(b.ROOT/b.inv.TOPOLOGIES)["diagrams"]}
        for bad in ({**b.PROFILES["Q25"],"reflection":False},
                    {**b.PROFILES["Q25"],"loop_map":dict(zip("klr","klr"))}):
            with self.assertRaises(ValueError):b.transform(topo,tops["Q22"],d,bad)

    def test_six_family_signed_coordinates_and_all_denominator_cancellations(self):
        # Expected maps are fixed independently from the production profile table.
        cases={
            "Q05":("Q05_full",31,"klr",False,[1,2,3,2,4,5,6,7,8]),
            "Q42":("Q05_full",31,"rkl",True,[5,4,2,3,2,1,8,6,7]),
            "Q09":("Q09_full",32,"klr",False,[1,2,3,4,5,2,6,7,8]),
            "Q49":("Q09_full",32,"krl",True,[2,5,4,3,2,1,6,8,7]),
            "Q18":("Q18_full",36,"klr",False,[1,2,3,4,5,4,6,7,8]),
            "Q38":("Q18_full",36,"krl",True,[4,5,4,3,2,1,6,8,7]),
            "Q20":("Q20_full",38,"klr",False,[1,2,3,4,3,5,6,7,8]),
            "Q40":("Q20_full",38,"klr",True,[5,3,4,3,2,1,6,7,8]),
            "Q17":("Q17_full",61,"klr",False,[1,2,3,4,3,5,6,7,8]),
            "Q37":("Q17_full",61,"lkr",True,[5,3,4,3,2,1,7,6,8]),
            "Q12":("Q12_full",63,"klr",False,[1,2,3,4,5,4,6,7,8]),
            "Q35":("Q12_full",63,"lrk",True,[4,5,4,3,2,1,7,8,6]),
        }
        tops={r["id"]:r for r in b.inv.read_json(b.ROOT/b.inv.TOPOLOGIES)["diagrams"]}
        for g,(family,count,perm,reflection,mapping) in cases.items():
            with self.subTest(diagram=g):
                sig,d,topo,atoms,raw,reg,rules,mapped=b.context(b.ROOT,g)
                self.assertEqual(sig["basis"]["master_count"],count)
                self.assertEqual(sig["basis"]["family"],family)
                self.assertEqual(sig["profile"]["loop_map"],dict(zip("klr",perm)))
                self.assertEqual(sig["profile"]["reflection"],reflection)
                self.assertEqual(sig["raw_to_registered"],mapping)
                seed=[mapping.count(i) for i in range(1,13)]
                self.assertEqual(sig["seed"],seed)
                self.assertEqual(sig["physical_sign"],-1)
                self.assertEqual(abs(sp.linear_eq_to_matrix([rules[a] for a in atoms],atoms)[0].det()),1)
                self.assertTrue(all(sp.expand(x+reg[i-1])==0 for x,i in zip(mapped,mapping)))
                m2,m=sp.symbols("m2 m");mass={m2:m**2}
                field=b.core.ExactField(sig["symbols"],sig["points"])
                for i,x in enumerate(raw):
                    rows,_,_,_=b.direct.map_numerator(x.xreplace(rules).xreplace(mass),atoms,
                        [e.xreplace(mass) for e in mapped],[e.xreplace(mass) for e in reg],d["physical_count"],field)
                    result=seed.copy();result[mapping[i]-1]-=1
                    self.assertEqual(rows,[{"indices":result,"rational":field.encode(field.exact(1))}])
                profile=sig["profile"];rep=tops[profile["representative"]]
                with self.assertRaises(ValueError):
                    b.transform(topo,rep,d,{**profile,"reflection":not reflection})
                bad=dict(profile["loop_map"]);bad["k"],bad["l"]=bad["l"],bad["k"]
                with self.assertRaises(ValueError):
                    b.transform(topo,rep,d,{**profile,"loop_map":bad})

    def test_wrong_mapping_rejected(self):
        _,d,t,*_=b.context(b.ROOT,"Q48")
        tops={r["id"]:r for r in b.inv.read_json(b.ROOT/b.inv.TOPOLOGIES)["diagrams"]}
        bad={**b.PROFILES["Q48"],"loop_map":{"k":"k","l":"l","r":"r"}}
        with self.assertRaises(ValueError):
            b.transform(t,tops["Q08"],d,bad)

    def test_gaps_stop_before_synthesis(self):
        with patch.object(b.batch,"registry",return_value={}),patch.object(b,"prepare",return_value=({}, {}, None)), \
             patch.object(b,"reuse_report",return_value=({"status":"SAVED_FORM_CLOSURE_GAPS"},())):
            self.assertEqual(b.main(b.ROOT,"Q48"),2)

    def test_registered_skip(self):
        with patch.object(b.batch,"registry",return_value={"Q48":{}}),patch.object(b,"prepare",side_effect=AssertionError("reran registered diagram")):
            self.assertEqual(b.main(b.ROOT,"Q48"),0)


if __name__=="__main__":
    unittest.main()
