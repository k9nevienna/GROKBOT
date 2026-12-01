import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import json
import io
import zipfile
import sys
import importlib.util
import numpy as np
import pandas as pd
from research.evaluation import summarize, paired, deflated, validate_returns
from research.engine import verify_data, wallet_returns, day
from paper.import_kraken import convert
from paper.run_paper import CANDIDATES, candidate_config

class ResearchTest(unittest.TestCase):
    def test_strict_calendar_and_statistics(self):
        r=pd.Series([.1,-.1,.2],index=pd.date_range("2020-01-01",periods=3,tz="UTC"))
        out=summarize(r)
        self.assertAlmostEqual(out["net_return"],.188)
        self.assertAlmostEqual(out["max_drawdown"],-.1)
        self.assertIsNone(deflated(r,[.1]))
        with self.assertRaises(ValueError): validate_returns(r.iloc[[0,2]])
        with self.assertRaises(ValueError): validate_returns(r*float("nan"))
    def test_baseline_config_variants(self):
        for name,tf in CANDIDATES.items():
            c=candidate_config(name)
            self.assertEqual(c["strategy"],name)
            self.assertEqual(c["timeframe"],tf)
            self.assertIs(c["dry_run"],True)
    def test_manifest_validation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/"XBTEUR_1440.csv"
            src.write_text("0,10,12,9,11,100,5\n86400,11,12,10,11,100,5\n")
            convert(src,p/"out","BTC/EUR",1440,0,172800)
            verify_data(p/"out","BTC/EUR","1d",0,172800)
            with self.assertRaises(ValueError): verify_data(p/"out","BTC/EUR","1d",0,259200)
            f=p/"out/BTC_EUR-1d.json";f.write_text(f.read_text()+" ")
            with self.assertRaises(ValueError): verify_data(p/"out","BTC/EUR","1d",0,172800)
    def test_wallet_archive_normalization(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.zip";start=day("20210101");end=day("20210104")
            d=pd.DataFrame({"date":pd.to_datetime([start+86400,start+86400,start+172800],unit="s",utc=True),"currency":["EUR","BTC","EUR"],"rate":[1,100,1],"balance":[5,.1,16]})
            buf=io.BytesIO();d.to_feather(buf)
            result={"strategy":{"K9Momentum":{"backtest_start_ts":start*1000,"backtest_end_ts":(end-86400)*1000,"final_balance":17}}}
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("test.json",json.dumps(result));z.writestr("test_K9Momentum_wallet.feather",buf.getvalue())
            r,_=wallet_returns(p,"K9Momentum",start,end,"1d")
            self.assertEqual(len(r),3);self.assertAlmostEqual(np.prod(1+r),17/15)
    def test_adapter_signals_match_upstream(self):
        from cryptobt.signals import ma_crossover, tsmom
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"third_party/cctlab/src"))
        from cctlab.signals import donchian_state
        close=pd.Series(100+np.sin(np.arange(500)/8)*10+np.arange(500)*.02)
        for name,expected in [("K9Momentum",tsmom(close,60)),("K9SmaCross",ma_crossover(close,20,100)),("K9Donchian",donchian_state(close,20)["pos_20"])]:
            path=Path(__file__).resolve().parents[1]/"paper/strategies"/(name+".py")
            spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
            instance=getattr(m,name)({})
            frame=instance.populate_indicators(pd.DataFrame({"close":close}),{"pair":"BTC/EUR"})
            np.testing.assert_allclose(frame["target"],expected,equal_nan=True)

    def test_paired_resampling_constant_benchmark(self):
        r=pd.Series(np.sin(np.arange(100))*.01,index=pd.date_range("2020-01-01",periods=100,tz="UTC"))
        self.assertIsNone(paired(r,r*0))
        result=paired(r,r,n_boot=100)
        self.assertAlmostEqual(result["observed_diff"],0)
        self.assertNotIn("p_value",result)
    def test_local_archive_rejects_wrong_checksum(self):
        from research.kraken_archive import acquire
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); archive=p/"bad.zip";archive.write_bytes(b"bad")
            with self.assertRaises(ValueError): acquire(p/"data",0,86400,archive)
            self.assertFalse((p/"data").exists())
