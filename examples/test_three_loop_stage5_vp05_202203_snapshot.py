import tempfile,unittest
from pathlib import Path
from examples import three_loop_vp05_modular_snapshot as s

class SnapshotTests(unittest.TestCase):
    def test_codec(self):
        a=(1,)*12;b=(0,)*12
        piv={a:{a:1,b:7}}
        data=s.encode(piv)
        self.assertEqual(s.decode(data,101,lambda k:k,lambda k:True,1,2,lambda:None),piv)
        with self.assertRaises(ValueError):
            s.decode(data,7,lambda k:k,lambda k:True,1,2,lambda:None)
        with self.assertRaises(ValueError):
            s.decode(data,101,lambda k:k,lambda k:True,1,3,lambda:None)
        with self.assertRaises(ValueError):
            s.decode(data,101,lambda k:tuple(-x for x in k),lambda k:True,1,2,lambda:None)
    def test_hash_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"cache.json"
            sha=s.dump(path,{"proof":False})
            self.assertEqual(s.load(path,sha),{"proof":False})
            with self.assertRaises(ValueError):s.dump(path,{})
            path.write_text("{}",encoding="utf-8")
            with self.assertRaises(ValueError):s.load(path,sha)

if __name__=="__main__":
    unittest.main()
