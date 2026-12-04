import unittest
from examples.three_loop_stage5_recovery_preflight import receipt_state,TARGETS,DEFERRED

class RecoveryPreflightTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(len(TARGETS),4)
        self.assertEqual(len(DEFERRED),7)
    def test_completed(self):
        self.assertEqual(receipt_state({"success":True,"reason":"kira_exit","kira_returncode":0},True),"COMPLETED")
    def test_historical_stop(self):
        for code in (-15,-9):
            self.assertEqual(receipt_state({"success":False,"reason":"ram_stop","kira_returncode":code},True),"HISTORICAL_RAM_STOP")
    def test_prepared(self):
        self.assertEqual(receipt_state(None,False),"PREPARED_ONLY")
    def test_unreceipted_runtime(self):
        self.assertEqual(receipt_state(None,True),"UNKNOWN_RUNTIME")
    def test_other_stop(self):
        for reason,code in (("host_stop",-15),("time_stop",-15),("ram_stop",1),("kira_exit",1)):
            self.assertEqual(receipt_state({"success":False,"reason":reason,"kira_returncode":code},True),"OTHER_STOP_REVIEW")
