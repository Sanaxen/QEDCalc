"""Repeated propagator and exact signed linear coordinate tests."""
import unittest
import sympy as sp
from examples import three_loop_q08_coefficient_prepare as q
from three_loop import exact_master_coefficient_api as core

class Q08MappingTests(unittest.TestCase):
    def test_repeated_physical_seed_and_sign(self):
        x,y=sp.symbols("x y");m,d,z=sp.symbols("m d z")
        field=core.ExactField(q.SYMBOLS,q.POINTS)
        registered=(x+m**2,y)
        raw=(-(x+m**2),-(x+m**2),-y)
        rows,seed,mapping,sign=q.map_numerator(d*x+z,(x,y),raw,registered,2,field)
        self.assertEqual((seed,mapping,sign),((2,1),(1,1,2),-1))
        decoded={tuple(r["indices"]):field.decode(r["rational"]).as_expr() for r in rows}
        self.assertEqual(decoded,{(1,1):-d,(2,1):d*m**2-z})

    def test_actual_registered_q08_repeated_mapping(self):
        basis,_,defs,_,_=q.inv.load_scope(q.ROOT)
        self.assertEqual(basis[q.F]["master_count"],12)
        registered=q.registered_expressions(defs["families"][q.F])
        topo=next(x for x in q.inv.read_json(q.ROOT/q.inv.TOPOLOGIES)["diagrams"] if x["id"]==q.G)
        raw=[]
        for i in range(1,topo["open_vertices"]):
            vec={"p":1,"q":int(i<topo["external_vertex"])}
            for e in topo["photon_edges"]:
                if min(e["a"],e["b"])<=i<max(e["a"],e["b"]):
                    vec[e["label"]]=-1
            raw.append(sp.Symbol("m2")-q.momentum_square(vec))
        raw.extend(-q.momentum_square({e["label"]:1}) for e in topo["photon_edges"])
        atoms=tuple(sorted(set().union(*(x.free_symbols for x in registered))-{sp.Symbol("m2"),sp.Symbol("z")},key=str))
        _,_,seed,mapping=q.solve_coordinates(raw,registered,atoms,7)
        self.assertEqual(mapping,(1,2,3,2,4,2,5,6,7))
        self.assertEqual(seed,(1,3,1,1,1,1,1,0,0,0,0,0))

    def test_missing_and_singular_coordinates_fail(self):
        x,y=sp.symbols("x y")
        with self.assertRaises(ValueError):
            q.solve_coordinates((-x,),(x,y),(x,y),2)
        with self.assertRaises(ValueError):
            q.solve_coordinates((-x,),(x,2*x),(x,y),1)

if __name__=="__main__":
    unittest.main()
