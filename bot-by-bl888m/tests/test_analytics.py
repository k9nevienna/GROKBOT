import importlib.util
import unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("bl888m_analytics",Path(__file__).resolve().parents[1]/"analytics.py")
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
class AnalyticsTests(unittest.TestCase):
    def test_net_r(self):
        r=a.expectancy([{"profit_abs":1.6,"stake_amount":10},{"profit_abs":-.8,"stake_amount":10}])
        self.assertAlmostEqual(r["mean_net_r"],.5)
        self.assertAlmostEqual(r["shrunk_net_ev_r"],.5)
    def test_drawdown(self):
        self.assertAlmostEqual(a.max_drawdown([.1,-.2,.1]),.2)
        r=a.drawdown_bootstrap([.01,-.01]*40,runs=20)
        self.assertGreaterEqual(r["bootstrap_p95_daily_drawdown"],0)
    def test_empty(self):
        self.assertIsNone(a.expectancy([]))
        self.assertIsNone(a.drawdown_bootstrap([0]*5))
