import unittest
from copy import deepcopy
from pipeline import Replay, screen

def candidate(mint="m", ts=700):
    base = dict(asof=ts, source="synthetic test fixture")
    return dict(kind="candidate", mint=mint, ts=ts,
      gates={
        "RUG":dict(base,mint_revoked=True,freeze_revoked=True,liquidity_protected=True,sell_simulation_ok=True,unsafe_extensions=False),
        "BUNDLE":dict(base,sniper_share=.10,dev_share=.10,coordinated_bundles=False),
        "WHALES":dict(base,wallets=[dict(address=str(i),cluster=str(i),qualified_before_observation=True,holding_now=True) for i in range(3)]),
        "HEAT":dict(base,organic_volume_5m=300,organic_volume_previous_5m=100,wash_screen_complete=True,window_seconds=300)},
      quote=dict(base,bid=1,ask=1.01,liquidity_usd=1000,max_notional_usd=100,currency="USD"))

def launched():
    r=Replay()
    r.process(dict(kind="launch",mint="m",ts=100))
    return r

class PipelineTests(unittest.TestCase):
    def test_all_four(self):
        self.assertTrue(all(x["go"] for x in screen(candidate())))
    def test_rug_short_circuits(self):
        e=candidate(); e["gates"]["RUG"]["mint_revoked"]=False
        self.assertEqual(len(screen(e)),1); self.assertFalse(screen(e)[0]["go"])
    def test_missing_and_future(self):
        for value in (None,701,669):
            e=candidate(); e["gates"]["RUG"]["asof"]=value
            self.assertFalse(screen(e)[0]["go"])
    def test_bundle_boundary(self):
        e=candidate();e["gates"]["BUNDLE"]["sniper_share"]=.20
        self.assertEqual(len(screen(e)),2);self.assertFalse(screen(e)[-1]["go"])
    def test_wallet_cluster_dedup(self):
        e=candidate()
        for w in e["gates"]["WHALES"]["wallets"]:w["cluster"]="same"
        self.assertFalse(screen(e)[-1]["go"]);self.assertEqual(len(screen(e)),3)
    def test_heat_zero_baseline(self):
        e=candidate();e["gates"]["HEAT"]["organic_volume_previous_5m"]=0
        self.assertFalse(screen(e)[-1]["go"])
    def test_launch_and_wait(self):
        r=launched();r.process(candidate(ts=699));self.assertFalse(r.positions)
        r.process(candidate());self.assertIn("m",r.positions)
    def test_no_quote_no_fill(self):
        r=launched();e=candidate();e.pop("quote");r.process(e)
        self.assertFalse(r.positions);self.assertEqual(r.cash,100)
    def test_duplicate(self):
        r=launched();r.process(candidate());r.process(candidate())
        self.assertEqual(r.counts["SCREENED"],1)
    def test_exit_liquidity_and_no_fabricated_fill(self):
        r=launched();r.process(candidate())
        r.process(dict(kind="tick",mint="m",ts=701))
        self.assertIn("m",r.positions);self.assertFalse(r.closed)
        e=candidate(ts=702);e["kind"]="tick";e["quote"]["liquidity_usd"]=600
        r.process(e);self.assertEqual(len(r.closed),1);self.assertNotIn("m",r.positions)
        self.assertLess(r.cash,100)
    def test_gap_halts(self):
        r=launched();r.process(dict(kind="feed_gap",ts=500));r.process(candidate())
        self.assertTrue(r.halted);self.assertFalse(r.positions)
    def test_chronology(self):
        r=launched()
        with self.assertRaises(ValueError):r.process(dict(kind="launch",mint="x",ts=99))

if __name__=="__main__":unittest.main()
