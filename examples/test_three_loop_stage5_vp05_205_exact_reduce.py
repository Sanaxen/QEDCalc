import tempfile
import unittest
from examples.three_loop_stage5_vp05_205_exact_reduce import *
M=(1,0,1,1,0,0,1,1,0,0,0,0)
T=(2,)+M[1:]
L=(1,0,0,1,0,0,1,1,0,0,0,0)
N=(2,)+L[1:]


class Tests(unittest.TestCase):
    def test_exact_reduction(self):
        d,z=F.gens
        masters={M,L};targets={T};piv={}
        order=lambda k:ordering(k,masters,targets)
        def elim(row,k,p):
            c=row[k]
            for j,v in p.items():
                q=row.get(j,F.zero)-c*v
                if q:row[j]=q
                else:row.pop(j,None)
        def norm(row,k):return {j:c/row[k] for j,c in row.items()}
        for source in ({N:d,L:-z},{T:d,N:-F.one,M:-F.one}):
            kind,k,row=advance(source,order,masters,piv.get,elim,norm)
            self.assertEqual(kind,"pivot");piv[k]=row
        self.assertEqual(normal_form({T:F.one},order,piv.get,elim),{M:1/d,L:z/d**2})
        self.assertEqual(advance({M:F.one},order,masters,piv.get,elim,norm)[0],"relation")
        self.assertEqual(advance({N:d,L:-z},order,masters,piv.get,elim,norm)[0],"dependent")

    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"c.db"
            fp="seed"
            with closing(open_checkpoint(path,fp)) as db:
                blob=b"row";sha=hashlib.sha256(blob).hexdigest();key=json.dumps(N)
                c=chain(fp,0,"pivot",key,sha)
                with db:db.execute("INSERT INTO steps VALUES(?,?,?,?,?,?)",(0,"pivot",key,blob,sha,c))
                self.assertEqual(verify_prefix(db,fp,2),(1,c,{N:0},0))
            with closing(open_checkpoint(path,fp)) as db:
                self.assertEqual(verify_prefix(db,fp,2)[0],1)
                with db:db.execute("UPDATE steps SET blob=?",(b"bad",))
                with self.assertRaises(RuntimeError):verify_prefix(db,fp,2)
