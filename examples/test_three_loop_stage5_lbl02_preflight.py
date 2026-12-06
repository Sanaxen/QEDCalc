import unittest
from examples.three_loop_stage5_lbl02_preflight import receipt_state
class ReceiptTests(unittest.TestCase):
    def test_completed(self):
        self.assertEqual(receipt_state({"success":True,"reason":"kira_exit","kira_returncode":0},True),"COMPLETED")
    def test_time_stop(self):
        for code in (-15,-9):
            self.assertEqual(receipt_state({"success":False,"reason":"time_stop","kira_returncode":code},True),"HISTORICAL_TIME_STOP")
    def test_unknown(self):
        self.assertEqual(receipt_state(None,True),"UNKNOWN_RUNTIME")
        self.assertEqual(receipt_state(None,False),"PREPARED_ONLY")
    def test_other_stop(self):
        self.assertEqual(receipt_state({"success":False,"reason":"ram_stop","kira_returncode":-15},True),"OTHER_STOP_REVIEW")
