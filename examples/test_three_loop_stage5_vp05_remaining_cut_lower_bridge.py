import copy
import unittest
from examples import three_loop_stage5_vp05_remaining_cut_lower_bridge as m


class BridgeTests(unittest.TestCase):
    def fixture(self,top=238):
        sec,expr=m.cutmod.query(top)
        target=next(iter(expr))
        master=list(target);master[2]=1;master=tuple(master)
        cm={master}
        for i in range(1,5):
            k=list(master);k[0]=-i;cm.add(tuple(k))
        lower=list(master);lower[2]=0;lower=tuple(lower)
        row={target:m.F.one,master:-m.F.one,lower:-m.F.one}
        witnesses=[]
        for pt in m.POINTS:
            witnesses.append(dict(point=pt,expression=list(expr.items()),
                cut_remainder=[(master,1)],lower_remainder=[(lower,1)],weights=[(0,1)],
                candidate_only_cut=True,full_source_replay=True))
        receipt=dict(status=m.cutmod.STATUS,top=top,cut_sector=sec,cut_masters=sorted(cm),
            code_sha256=m.CUT_CODE,prior_sha256=m.cutmod.REPORTS[top][1],row_count=1,
            sources=[dict(index=0,kind="raw_ibp",seed=target,source_path="raw",source_sha256="hash")],
            witnesses=witnesses,candidate_relations=[0,0],singular_source_indices=[[],[]],
            evidence={"raw":"hash"},production_inserted=False,full_closure_proven=False,promotion_ready=False)
        return receipt,row,master,lower

    def test_full_replay_and_tamper(self):
        rec,row,master,lower=self.fixture()
        f=m.replay_cut(rec,238,lambda ref:row)
        self.assertEqual(f,[{master:1,lower:1}]*2)
        bad=copy.deepcopy(rec);bad["witnesses"][0]["lower_remainder"]=[(lower,2)]
        with self.assertRaises((ValueError,RuntimeError,AssertionError)):
            m.replay_cut(bad,238,lambda ref:row)

    def test_compose_difference(self):
        a,b=m.RESIDUALS[237];master=(1,0,1,0,0,1,1,1,0,0,0,0)
        p=m.POINTS[0][0]
        self.assertEqual(m.compose(237,{a:7,b:p-7,master:4},{master:3},{master},p),{master:25})
        with self.assertRaises((ValueError,RuntimeError,AssertionError)):
            m.compose(237,{a:7,b:7,master:4},{master:3},{master},p)

    def test_lower_plan_priority_no_reuse(self):
        _,_,_,k=self.fixture()
        ij=(0,0);plan=m.lower_plan({k},set(),(ij,),3)
        self.assertEqual(plan[0],k)
        self.assertTrue(all(m.sector(j)==m.sector(k) for j in plan))
        self.assertNotIn(k,m.lower_plan({k},{(k,ij)},(ij,),3))

    def test_relation_block(self):
        rec,_,_,_=self.fixture();rec["candidate_relations"]=[1,0]
        with self.assertRaises((ValueError,RuntimeError,AssertionError)):
            m.validate_cut(rec,238)


if __name__=="__main__":unittest.main()
