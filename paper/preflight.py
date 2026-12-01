#!/usr/bin/env python3
"""Resolve real Freqtrade strategy/config, smoke-test indicators, optionally read public market."""
import json
import math
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from freqtrade.configuration import Configuration
from freqtrade.configuration.config_validation import validate_config_consistency
from freqtrade.enums import RunMode
from freqtrade.resolvers import StrategyResolver, ExchangeResolver

def check(ok, message):
    if not ok:
        raise RuntimeError(message)

def run(config_path, strategy_path, runtime, market=False):
    requested=json.loads(config_path.read_text())
    cfg = Configuration({"config":[str(config_path)],"user_data_dir":str(runtime),
                         "strategy":requested["strategy"],"strategy_path":str(strategy_path.parent)},
                        RunMode.DRY_RUN).get_config()
    check(cfg["dry_run"] is True and cfg["exchange"]["key"]=="" and
          cfg["exchange"]["secret"]=="" and cfg["fee"]==.008,
          "Effective config is not the expected credential-free paper config")
    strategy=StrategyResolver.load_strategy(cfg)
    check(Path(strategy.__file__).resolve()==strategy_path.resolve(), "Unexpected strategy resolved")
    validate_config_consistency(cfg)
    check(not any(cfg.get(k, {}).get("enabled", False) for k in
                  ("telegram", "api_server", "discord", "webhook", "external_message_consumer")),
          "Effective config enables remote controls")
    check(strategy.timeframe==requested["timeframe"] and not strategy.can_short and
          not strategy.position_adjustment_enable, "Unexpected strategy mode")
    # Synthetic candles are an API/indicator smoke test, never a market backtest.
    i=np.arange(800,dtype=float)
    close=100+0.03*i+5*np.sin(i/8)
    frame=pd.DataFrame({"date":pd.date_range("2020-01-01",periods=len(i),freq=requested["timeframe"],tz="UTC"),
        "open":close-.15,"high":close+.4,"low":close-.4,"close":close,"volume":100+i})
    metadata={"pair":"BTC/EUR"}
    frame=strategy.populate_indicators(frame,metadata)
    frame=strategy.populate_entry_trend(frame,metadata)
    frame=strategy.populate_exit_trend(frame,metadata)
    columns=["rsi","ema5","ema10","adx"] if requested["strategy"]=="hlhb" else ["target"]
    check(np.isfinite(frame[columns].iloc[max(100,strategy.startup_candle_count):].to_numpy()).all(),
          "Indicator smoke test produced nonfinite values")
    check({"enter_long","exit_long"} <= set(frame.columns), "Missing signal columns")
    result={"strategy":strategy.__class__.__name__,"stoploss":strategy.stoploss,
            "startup_candle_count":strategy.startup_candle_count,"synthetic_smoke":"PASS"}
    if market:
        ex=ExchangeResolver.load_exchange(cfg,validate=True)
        try:
            available=cfg["dry_run_wallet"]*cfg["tradable_balance_ratio"]
            records=[]
            for pair in cfg["exchange"]["pair_whitelist"]:
                ticker=ex.fetch_ticker(pair)
                price=ticker.get("ask")
                check(price is not None and math.isfinite(price) and price>0, "Invalid public ask for "+pair)
                minimum=ex.get_min_pair_stake_amount(pair,price,strategy.stoploss)
                eligible=(minimum is not None and math.isfinite(minimum) and minimum>0 and minimum<=available)
                records.append({"pair":pair,"ask":price,"minimum_stake":minimum,
                                "available_initial_stake":available,"eligible":eligible})
            result["markets"]=records
            print(json.dumps(result),flush=True)
            check(any(x["eligible"] for x in records),"No pair meets the initial EUR 15 wallet constraints")
        finally:
            ex.close()
    else:
        print(json.dumps(result),flush=True)
    return result

if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]=="market")
