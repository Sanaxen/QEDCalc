import hashlib,sqlite3,tempfile,unittest
from contextlib import closing
from pathlib import Path
from examples.three_loop_stage5_vp05_203_uv_unit_migration import migrate

class MigrationTests(unittest.TestCase):
    def fixture(self,root):
        src=root/"old.db";dst=root/"new.db"
        with closing(sqlite3.connect(src)) as db:
            db.executescript("CREATE TABLE meta (id INTEGER PRIMARY KEY,fp TEXT,done INTEGER);CREATE TABLE finished (idx INTEGER PRIMARY KEY,key TEXT);CREATE TABLE pivots (idx INTEGER PRIMARY KEY,key TEXT,payload BLOB,sha TEXT);CREATE TABLE active (id INTEGER PRIMARY KEY,idx INTEGER,steps INTEGER,payload BLOB,sha TEXT);")
            with db:
                db.execute("INSERT INTO meta VALUES (1,'old',2)")
                db.executemany("INSERT INTO finished VALUES (?,?)",[(0,"k"),(1,None)])
                db.execute("INSERT INTO pivots VALUES (0,'k',?,?)",(b"data",hashlib.sha256(b"data").hexdigest()))
        return src,dst
    def test_migrate_resume_and_immutable(self):
        with tempfile.TemporaryDirectory() as tmp:
            src,dst=self.fixture(Path(tmp));before=src.read_bytes()
            sha=migrate(src,dst,"new","old",2)
            with closing(sqlite3.connect(dst)) as db:
                with db:
                    db.execute("INSERT INTO finished VALUES (2,NULL)")
                    db.execute("UPDATE meta SET done=3")
            self.assertEqual(migrate(src,dst,"new","old",2),sha)
            self.assertEqual(src.read_bytes(),before)
            with closing(sqlite3.connect(dst)) as db:
                with db:db.execute("UPDATE pivots SET payload='bad'")
            with self.assertRaises((RuntimeError,TypeError)):migrate(src,dst,"new","old",2)
    def test_reject_wrong_count_or_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            src,dst=self.fixture(Path(tmp))
            with self.assertRaises(RuntimeError):migrate(src,dst,"new","old",3)
            with closing(sqlite3.connect(src)) as db:
                with db:db.execute("INSERT INTO active VALUES (1,2,1,X'00','x')")
            with self.assertRaises(RuntimeError):migrate(src,dst,"new","old",2)
            self.assertFalse(dst.exists())

if __name__=="__main__":unittest.main()
