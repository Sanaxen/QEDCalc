import unittest
from examples import three_loop_stage5_vp05_parent204_inverse_radial as m

class InverseRadialTest(unittest.TestCase):
    def test_derivation(self):
        L,P,J,_=m.inverse_rules();d=m.d;s=m.sp
        self.assertEqual(s.cancel(L-(d-2)/(2*(d-3))),0)
        self.assertEqual(s.cancel(P-(d-2)**2/(4*(d-3))),0)
        self.assertEqual(s.cancel(4*(d-4)*J[0]-(3*d-8)),0)
        self.assertEqual(s.cancel(4*(d-4)*J[1]+8*P),0)
    def test_scope(self):
        _,P,J,_=m.inverse_rules()
        k=list(m.BASE);k[4]=1
        self.assertEqual(m.inverse_value(k,P,J),J)
        k[2]=0;k[3]=2
        self.assertEqual(m.inverse_value(k,P,J),(0,P))
        k[6]=0;k[7]=2
        self.assertEqual(m.inverse_value(k,P,J),(0,0))
        k[0]=1
        with self.assertRaises(ValueError):m.inverse_value(k,P,J)
    def test_actual_saved_constraints(self):
        if not m.SOURCE.is_file():self.skipTest("Host evidence unavailable")
        m.b.r.check_pins({str(m.SOURCE):m.SHA})
        data=m.b.v.load(m.SOURCE);U=tuple(data["unresolved_initial_integral"])
        _,P,J,_=m.inverse_rules()
        keys={tuple(k) for item in data["checks"] for k in item["unknown"]}
        rules={k:m.clean(dict(zip((m.BASE,m.MASTER),m.inverse_value(k,P,J)))) for k in keys}
        solution,cs,rows=m.solve_rows(data["checks"],U,rules)
        self.assertEqual(len(cs),4)
        self.assertEqual(len(rows),180)
        self.assertEqual(m.sp.cancel(solution[m.BASE]-(m.d-3)*(3*m.d-10)*(3*m.d-8)/(64*(m.d-4))),0)
        self.assertEqual(m.sp.cancel(solution[m.MASTER]+(m.d-2)**3/(32*(m.d-4))),0)

if __name__=="__main__":unittest.main()
