"""Developer-side BL888M research orchestration; never executes trades."""
import argparse
import calendar
import hashlib
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analytics import cohort_details

STRATEGY = "K9BL888MSqueeze"
UTC = timezone.utc

def require(ok, message):
    if not ok:
        raise ValueError(message)

def date(s):
    return datetime.strptime(s, "%Y%m%d").replace(tzinfo=UTC)

def months(d, n):
    month = d.month - 1 + n
    y, m = d.year + month // 12, month % 12 + 1
    return d.replace(year=y, month=m, day=min(d.day, calendar.monthrange(y, m)[1]))

def folds(first, end):
    d, end = date(first), date(end)
    require(d.day == end.day == 1, "Use first-of-month boundaries")
    result = []
    while months(d, 15) <= end:
        result.append(tuple(x.strftime("%Y%m%d") for x in (d, months(d, 12), months(d, 15))))
        d = months(d, 3)
    require(len(result) >= 1, "No complete 12/3-month fold")
    return result

def finite_positive(x):
    return type(x) in (float, int) and math.isfinite(x) and x > 0

def load_config(path):
    c = json.loads(path.read_text())
    for k in ("lab_name", "existing_data_sources", "timezone", "morning_brief_time", "brief_channel"):
        require(isinstance(c.get(k), (str, list)) and bool(c[k]), "Intake required: " + k)
    for k in ("max_risk_per_trade_eur", "max_daily_loss_eur", "max_drawdown_fraction"):
        require(finite_positive(c.get(k)), "Intake required: " + k)
    require(c["max_risk_per_trade_eur"] <= 15 and c["max_daily_loss_eur"] <= 15 and c["max_drawdown_fraction"] <= 1, "Invalid risk limits")
    ZoneInfo(c["timezone"])
    for value in [c["morning_brief_time"], *c["scan_times_local"]]:
        datetime.strptime(value, "%H:%M")
    require(c["markets"] == ["BTC/EUR", "ETH/EUR"] and c["paper_capital_eur"] == 15
            and c["max_leverage"] == 1 and c["shorting"] is False
            and c["strategy"] == STRATEGY and c["fee_per_side"] == .008
            and c["timeframes"] == ["4h"], "Unsupported K9 experiment configuration")
    require(type(c["maximum_setups"]) is int and 1 <= c["maximum_setups"] <= 3
            and type(c["variant_ceiling"]) is int and 1 <= c["variant_ceiling"] <= 50
            and c["min_oos_trades"] >= 100 and c["min_analog_count"] >= 50
            and c["min_ev_r"] >= .15 and c["minimum_score"] >= 8,
            "Cannot weaken evidence thresholds")
    require(type(c.get("max_trades_per_day")) is int and c["max_trades_per_day"] > 0
            and bool(c.get("experience_level")), "Complete remaining intake")
    require(c["first_train"] == "20210101" and c["last_test_end"] == "20261001",
            "New dates require separately preregistered experiment")
    return c

def output_dir(path):
    p = path.resolve()
    require(not p.is_relative_to(ROOT), "Output must be outside repository")
    p.mkdir(parents=True, exist_ok=True)
    return p

def freeze(path, payload):
    raw = json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n"
    if path.exists():
        require(path.read_text() == raw, "Frozen experiment changed: " + str(path))
    else:
        with path.open("x") as f:
            f.write(raw)

def plan(c, out):
    fs = folds(c["first_train"], c["last_test_end"])
    freeze(out / "plan.json", {"config": c, "folds": fs,
           "fees": [.008, .016], "strategy": STRATEGY, "variants": 1})
    return fs

def anomaly(rows):
    require(len(rows) >= 101, "Insufficient closed candles")
    prior = rows[-101:-1]
    normal = statistics.median((r[2] - r[3]) / r[1] for r in prior)
    last = rows[-1]
    ratio = (last[2] - last[3]) / last[1] / normal if normal > 0 else None
    width = (max(r[2] for r in prior[-20:]) - min(r[3] for r in prior[-20:])) / prior[-1][4]
    widths = [(max(r[2] for r in prior[i-20:i]) - min(r[3] for r in prior[i-20:i])) / prior[i-1][4]
              for i in range(20, len(prior)+1)]
    return {"range_multiple": ratio, "range_compression": width / statistics.median(widths) if statistics.median(widths)>0 else None,
            "close_breakout": last[4] > max(r[2] for r in prior[-20:]),
            "momentum_20": last[4]/prior[-20][4]-1, "last_candle_ms": last[0]}

def live_rows(pair, end):
    import ccxt
    exchange=ccxt.kraken({"enableRateLimit":True, "timeout":15000})
    rows=exchange.fetch_ohlcv(pair, "4h", limit=150)
    closed=[r for r in rows if r[0]<end*1000]
    require(len(closed)>=101 and closed[-1][0]==(end-14400)*1000, "Missing current closed candles")
    require(all(b[0]-a[0]==14400000 for a,b in zip(closed,closed[1:])), "Live candle gap")
    require(all(len(r)==6 and all(math.isfinite(x) for x in r) and 0<r[3]<=min(r[1],r[4])<=max(r[1],r[4])<=r[2] and r[5]>=0 for r in closed), "Invalid live candles")
    source={"exchange":"kraken","endpoint":"https://api.kraken.com/0/public/OHLC",
            "retrieved_utc":datetime.now(UTC).isoformat(),
            "sha256":hashlib.sha256(json.dumps(closed,allow_nan=False).encode()).hexdigest()}
    return closed,source

def scout(c, data, out):
    from research.engine import verify_data
    now = datetime.now(UTC)
    end = int(now.timestamp()) // 14400 * 14400
    result = []
    for pair in c["markets"]:
        if data is None:
            rows,source=live_rows(pair,end)
            hi=end
            freeze(out/("candles-"+pair.replace("/","_")+"-"+str(end)+"-"+source["sha256"][:12]+".json"),
                   {"pair":pair,"end_exclusive":end,"rows":rows})
        else:
            path = data / (pair.replace("/", "_") + "-4h.json")
            manifest = json.loads(path.with_suffix(".manifest.json").read_text())
            hi = min(end, manifest["end_exclusive"])
            source = verify_data(data, pair, "4h", hi-101*14400, hi)
            require(source["source_authenticity"].startswith("official "), "Unverified source identity")
            rows = [r for r in json.loads(path.read_text()) if r[0] < hi*1000]
        record = anomaly(rows)
        record.update(pair=pair, source=source, fresh=(hi == end))
        record["range_alert"] = record["range_multiple"] is not None and record["range_multiple"] > c["trigger_range_multiple"]
        result.append(record)
    stamp = now.strftime("%Y%m%dT%H%M%S%fZ")
    freeze(out / ("scan-"+stamp+".json"), {"utc": now.isoformat(), "markets": result,
        "unavailable": ["funding", "liquidations", "open_interest", "cross_venue", "event_calendar"],
        "status": "OBSERVATIONS_ONLY"})
    (out/"scan.md").write_text("# Scan\n\n"+json.dumps(result, indent=2)+"\n\nNo trade recommendation.\n")

def backtest(c, data, out):
    from research.engine import run
    fs = plan(c, out)
    target = out/"backtests"
    target.mkdir(exist_ok=True)
    # No parameter search. Each OOS interval occurs once; training runs are descriptive.
    for pair in c["markets"]:
        for tf in ("4h","1h"):
            m=json.loads((data/(pair.replace("/","_")+"-"+tf+".manifest.json")).read_text())
            require(m.get("source_authenticity","").startswith("official "), "Verify archive provenance before backtesting")
    for a,b,d in fs:
        for phase, lo, hi in (("train", a,b), ("oos", b,d)):
            for fee in (.008,.016):
                label = "bl888m-"+phase+"-"+lo+"-"+hi
                root, report = run(STRATEGY, label, fee, data, target,
                                   audit=False, window=(lo,hi), reuse=True)
                print(root, report["status"], flush=True)

def summarize_oos(reports):
    require(bool(reports), "No results")
    balance = 15.
    trades = 0
    passive = {"BTC/EUR": 1., "ETH/EUR": 1.}
    for r in reports:
        require(r["status"] == "EVALUATED_NOT_ADMITTED" and finite_positive(r["final_balance"]), "Invalid run")
        balance *= r["final_balance"] / 15.
        trades += r["trade_count"]
    return {"compounded_normalized_return": balance/15.-1, "trade_count": trades,
            "note": "Each fold resets EUR15; compounded returns are normalized, not a continuous wallet."}

def brief(c,out):
    expected = plan(c,out)
    groups = {fee: {} for fee in (.008,.016)}
    details = {fee: {} for fee in groups}
    for path in sorted((out/"backtests").glob("*/report.json")):
        r = json.loads(path.read_text())
        m = json.loads((path.parent/"manifest.json").read_text())
        if m["strategy"] != STRATEGY or r["fee"] not in groups: continue
        if not m["period"].startswith("bl888m-oos-"): continue
        require(r["strategy"] == m["strategy"] and r["period"] == m["period"] and r["fee"] == m["fee"], "Report/manifest mismatch")
        key = m["period"]
        require(key not in groups[r["fee"]], "Duplicate OOS run")
        archives = list((path.parent/"results").glob("*.zip"))
        require(len(archives)==1 and hashlib.sha256(archives[0].read_bytes()).hexdigest()==r["archive_sha256"], "Missing or changed native evidence")
        groups[r["fee"]][key] = r
        details[r["fee"]][key] = (path.parent,r,m)
    labels = {"bl888m-oos-"+b+"-"+d for a,b,d in expected}
    stats = {str(f): summarize_oos(list(g.values())) if g else None for f,g in groups.items()}
    complete = all(set(g)==labels for g in groups.values())
    analytics = {str(f):cohort_details([g[k] for k in sorted(g)]) if g else None for f,g in details.items()}
    gates = {str(i): "INCOMPLETE" for i in range(1,8)}
    if complete:
        gates["3"] = "PASS_FIXED_RULE_OOS" if stats["0.008"]["compounded_normalized_return"] > 0 else "FAIL"
        gates["7"] = "PASS_COUNT" if stats["0.008"]["trade_count"] >= c["min_oos_trades"] else "FAIL"
        if stats["0.016"]["compounded_normalized_return"] <= 0:
            gates["2"] = "FAIL_DOUBLE_FEE"
    if complete:
        base=analytics["0.008"]
        if stats["0.008"]["compounded_normalized_return"] <= max(0,*base["idealized_passive_normalized_returns"].values()):
            gates["6"]="FAIL_IDEALIZED_BASELINE"
        dd=base["daily_drawdown"]
        if dd and dd["bootstrap_p95_daily_drawdown"]>c["max_drawdown_fraction"]:
            gates["5"]="FAIL_DAILY_DRAWDOWN_STRESS"
    result = {"mode":"PAPER_RESEARCH_ONLY", "decision":"NO TRADE", "score":None, "complete_oos":complete,
              "gates":gates,"stats":stats,"analytics":analytics, "blockers":["independent mechanism review","full cost model",
              "robustness", "luck and trial-wide DSR", "matched random and feasible passive baselines",
              "current analog EV and regime fit", "risk sizing and independent approval"]}
    (out/"brief.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    (out/"brief.md").write_text("# Morning brief — NO TRADE\n\n"+json.dumps(result,indent=2)+"\n")
    (out/"shortlist.md").write_text("# Shortlist\n\nNo A+ setup; evidence incomplete.\n")
    (out/"killed.md").write_text("# Skeptic\n\n"+json.dumps(gates,indent=2)+"\n")
    print(json.dumps(result,indent=2))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("plan","scout","backtest","brief"))
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--data", type=Path)
    a = p.parse_args()
    c = load_config(a.config)
    out = output_dir(a.output)
    plan(c,out)
    if a.stage=="scout":
        scout(c,a.data.resolve() if a.data else None,out)
    elif a.stage=="backtest":
        require(a.data is not None, "Validated data directory required")
        backtest(c,a.data.resolve(),out)
    elif a.stage=="brief": brief(c,out)

if __name__ == "__main__":
    main()
