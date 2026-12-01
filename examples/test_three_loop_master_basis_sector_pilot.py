import unittest
import tempfile,json
from pathlib import Path
from examples.three_loop_master_basis_sector_pilot import group_targets,measure

class TestSectorPilot(unittest.TestCase):
    def test_group_exact_sector(self):
        a="Q28_full[0,1,-1,1,0,0,0,0,0,0,0,0]"
        b="Q28_full[0,2,0,1,0,0,0,0,0,0,0,0]"
        c="Q28_full[0,1,1,1,0,0,0,0,0,0,0,0]"
        self.assertEqual(group_targets("Q28_full",[a,b,c]),{10:[a,b],14:[c]})
    def test_invalid_targets(self):
        a="Q28_full[0,1,0,0,0,0,0,0,0,0,0,0]"
        for items in ([],[a,a],["Q28_full[1]"],["Q21_full[0,1,0,0,0,0,0,0,0,0,0,0]"],["Q28_full[0,0,0,0,0,0,0,0,0,0,0,0]"]):
            with self.assertRaises(ValueError):
                group_targets("Q28_full",items)
    def test_measure(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"standard_guard_exit.json").write_text(json.dumps({"success":True,"reason":"kira_exit","kira_returncode":0,"elapsed_s":5.1}),encoding="utf-8")
            rows=[{"elapsed_s":0,"ram_bytes":100,"swap_bytes":0,"free_bytes":1000},{"elapsed_s":5,"ram_bytes":200,"swap_bytes":10,"free_bytes":900}]
            (p/"standard_guard_metrics.jsonl").write_text("\n".join(map(json.dumps,rows)),encoding="utf-8")
            log=p/"solver.log";log.write_text("123 equations: 23 zero + 100 independent\n",encoding="utf-8")
            result=measure(p,log)
            self.assertEqual(result["sampled_peak_wsl_ram_bytes"],200)
            self.assertEqual(result["initial_wsl_ram_bytes"],100)
            self.assertEqual(result["max_reported_equations"],123)
            self.assertEqual(result["samples"],2)
            log.write_text("123 equations: 23 zero + 101 independent",encoding="utf-8")
            with self.assertRaises(RuntimeError):measure(p,log)
if __name__=="__main__":unittest.main()
