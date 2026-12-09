import unittest
from examples import three_loop_stage5_vp05_parent204_dotted as m

class TestScalarDots(unittest.TestCase):
    def test_base(self):
        _,dots=m.rules()
        self.assertEqual(dots[0],((3*m.d-8)/8,0))
    def test_bubble_ibp(self):
        self.assertEqual(m.verify_ibp(5),6)
    def test_geometry(self):
        m.verify_geometry(m.r.old.build_family_spec("VP05_full").propagators)

if __name__=="__main__":unittest.main()
