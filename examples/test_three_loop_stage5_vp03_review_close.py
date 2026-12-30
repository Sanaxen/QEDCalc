import copy
import unittest
from three_loop import vp03_operational_review_policy as p

def sample():
    base=[f"VP03_full[{i}]" for i in range(17)]
    targets=[f"VP03_full[{i}]" for i in range(17,37)]
    intermediate=[f"VP03_full[{i}]" for i in range(37,40)]
    term=lambda i,c:{"terms":[{"integral":i,"coefficient":c}]}
    new={k:term(base[0],"2") for k in targets}
    new.update({k:term(base[0],"2") for k in intermediate})
    old={k:term(base[0],"2") for k in targets}
    for k,i in zip(targets,intermediate):old[k]=term(i,"1")
    plan={"preferred":base,"original":base+targets,"frontier":intermediate}
    return {"original_rules":old},{"original_rules":{k:new[k] for k in targets},"direct_rules":new},plan

class ReviewCloseTests(unittest.TestCase):
    def test_cross_seed(self):
        a,b,plan=sample()
        self.assertEqual(len(p.cross_seed(a,b,plan)),20)
    def test_cross_seed_reject(self):
        a,b,plan=sample()
        b=copy.deepcopy(b);b["original_rules"][plan["original"][-1]]["terms"][0]["coefficient"]="3"
        with self.assertRaises(ValueError):p.cross_seed(a,b,plan)
    def test_intermediate_not_closed(self):
        a,b,plan=sample()
        b["direct_rules"][plan["frontier"][0]]["terms"][0]["integral"]=plan["frontier"][1]
        with self.assertRaises(ValueError):p.cross_seed(a,b,plan)
    def test_metadata_limits(self):
        from three_loop.canonical_family_registry import _master_basis_id,_basis_review
        self.assertEqual(_master_basis_id(p.FAMILY),p.BASIS)
        self.assertEqual(_basis_review(p.FAMILY)["master_basis_certification"],p.metadata())
        self.assertEqual(p.metadata()["operational_review"],p.REVIEW)
        self.assertTrue(all(not p.metadata()[k] for k in p.LIMITATIONS))

if __name__=="__main__":unittest.main()
