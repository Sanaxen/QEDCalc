import tempfile,unittest,os
from pathlib import Path
from examples import three_loop_vp05_modular_snapshot as s

class SnapshotTests(unittest.TestCase):
    def test_shared_host_guard(self):
        from examples import three_loop_stage5_vp05_202203_snapshot as runner
        self.assertIs(runner.windows_counters,s.f.windows_counters)
        self.assertIs(runner.check_host,s.f.check_host)
        self.assertIs(runner.Cap,s.f.Cap)
        if os.name=="nt":
            for sample in (runner.host_sample,s.f.host_sample,runner.host_sample):
                result=sample()
                self.assertGreater(result["working_set_bytes"],0)
                self.assertGreater(result["system_commit_limit_bytes"],0)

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
