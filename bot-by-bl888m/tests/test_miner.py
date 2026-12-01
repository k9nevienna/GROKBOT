import importlib.util
import unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location("miner", Path(__file__).resolve().parents[1]/"miner.py")
miner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(miner)

class MinerTests(unittest.TestCase):
    def test_folds(self):
        folds = miner.folds("20210101", "20261001")
        self.assertEqual(folds[0], ("20210101","20220101","20220401"))
        self.assertEqual(folds[-1][-1], "20261001")
        self.assertEqual(len(folds), 19)
        self.assertTrue(all(x[2]==y[1] for x,y in zip(folds,folds[1:])))
    def test_no_intake(self):
        with self.assertRaises(ValueError):
            miner.load_config(Path(__file__).resolve().parents[1]/"config.example.json")
    def test_scout(self):
        rows = [[i,100,101,99,100,1] for i in range(101)]
        self.assertEqual(miner.anomaly(rows)["range_multiple"],1)
        self.assertFalse(miner.anomaly(rows)["close_breakout"])
    def test_sparse(self):
        with self.assertRaises(ValueError): miner.anomaly([])
    def test_compounding(self):
        report={"status":"EVALUATED_NOT_ADMITTED","final_balance":16.5,"trade_count":2}
        r=miner.summarize_oos([report, report])
        self.assertAlmostEqual(r["compounded_normalized_return"],.21)
        self.assertEqual(r["trade_count"],4)
