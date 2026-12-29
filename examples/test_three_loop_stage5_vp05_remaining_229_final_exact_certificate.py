import unittest
from examples.three_loop_stage5_vp05_remaining_229_final_exact_certificate import *

class Tests(unittest.TestCase):
    def test_checkpoint(self):
        plan=RESIDUALS
        s=dict(fingerprint="a",entries=[dict(target=RES,path="proof1",sha256="x")])
        self.assertEqual(checkpoint_entries(s,"a",plan),s["entries"])
        with self.assertRaises(RuntimeError):checkpoint_entries(s,"b",plan)
        with self.assertRaises(RuntimeError):checkpoint_entries(s,"a",tuple(reversed(plan)))
    def test_certificate_validation(self):
        m=(0,)*12
        record=dict(target=RES,certificate_complete=True,candidate_only=True,source_replay_verified=True,
            independent_exact_combination_verified=True,samples=[True,True],candidate_relations=[],support=2,exact_rule=encode({m:F.one}))
        self.assertEqual(validate_summary(record,RES,{m},[{m:1},{m:1}]),{m:F.one})
        with self.assertRaises(RuntimeError):validate_summary(record,RES,{m},[{m:1},{m:2}])
    def test_101_symmetry(self):
        z=sp.Symbol("z");g=sp.Matrix([[1,-z/2],[-z/2,z]])
        v=[(0,)*5]*12
        v[0]=(1,0,0,0,0);v[2]=(1,1,0,0,0);v[5]=(0,1,0,0,0);v[6]=(0,0,1,0,0)
        partner=(1,0,2,0,0,1,1,0,0,0,0,0)
        tr=dict(sector=101,external=[[1,1],[0,-1]],mapping=[[1,1,0,0,0],[0,-1,0,0,0],[0,0,-1,0,0]],
            matched_lines=[[0,2,1],[2,0,1],[5,5,-1],[6,6,-1]])
        ref=dict(key=RES,map_index=0,transformed=encode({partner:F.one}),row=encode({RES:F.one,partner:-F.one}))
        self.assertEqual(verify_self_symmetry(dict(transforms=[tr]),ref,v,[1]*12,g),{RES:F.one,partner:-F.one})
        tr["matched_lines"][0][2]=-1
        with self.assertRaises(RuntimeError):verify_self_symmetry(dict(transforms=[tr]),ref,v,[1]*12,g)
    def test_229_symmetry(self):
        z=sp.Symbol("z");g=sp.Matrix([[1,-z/2],[-z/2,z]])
        v=[(0,)*5]*12
        v[0]=(1,0,0,0,0);v[2]=(0,1,0,0,0);v[5]=(0,1,0,0,1);v[6]=(0,0,1,0,0);v[7]=(1,0,1,0,0)
        partner=(1,0,1,0,0,1,1,2,0,0,0,0)
        tr=dict(sector=229,external=[[-1,0],[0,-1]],mapping=[[-1,0,0,0,0],[0,-1,0,0,0],[1,0,1,0,0]],
            matched_lines=[[0,0,-1],[2,2,-1],[5,5,-1],[6,7,1],[7,6,1]])
        ref=dict(key=RES229,map_index=0,transformed=encode({partner:F.one}),row=encode({RES229:F.one,partner:-F.one}))
        self.assertEqual(verify_self_symmetry(dict(transforms=[tr]),ref,v,[1]*12,g),{RES229:F.one,partner:-F.one})
