"""Risk-normalized descriptive evidence from native archived trades, not fabricated analogs."""
import csv
import hashlib
import json
import math
import random
import statistics
import zipfile

def valid(ok, message):
    if not ok:
        raise ValueError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def native_trades(root, report):
    archives = list((root/"results").glob("*.zip"))
    valid(len(archives)==1 and sha(archives[0])==report["archive_sha256"], "Native evidence mismatch")
    with zipfile.ZipFile(archives[0]) as z:
        native = json.loads(z.read(archives[0].stem+".json"))["strategy"][report["strategy"]]
    trades = native["trades"]
    valid(len(trades)==report["trade_count"], "Trade count mismatch")
    valid(math.isclose(float(native["final_balance"]),float(report["final_balance"]),rel_tol=1e-10), "Balance mismatch")
    valid(all(math.isfinite(float(t["profit_abs"])) and float(t["stake_amount"])>0 for t in trades), "Invalid trades")
    return trades

def expectancy(trades, stop_fraction=.08, prior_strength=20, base_rate=.5):
    """Net realized R; cost already deducted by Freqtrade. R is planned stop
    risk excluding gap execution and fees, not a bound on actual losses.
    Shrinkage prior is explicit and illustrative, not a learned market base rate.
    """
    valid(0<stop_fraction<1 and prior_strength>=0 and 0<=base_rate<=1, "Invalid assumptions")
    rs=[float(t["profit_abs"])/(float(t["stake_amount"])*stop_fraction) for t in trades]
    if not rs:
        return None
    wins=[r for r in rs if r>0]
    losses=[r for r in rs if r<=0]
    p=(len(wins)+prior_strength*base_rate)/(len(rs)+prior_strength)
    avg_win=statistics.mean(wins) if wins else None
    avg_loss=-statistics.mean(losses) if losses else None
    return {"n":len(rs),"win_rate":len(wins)/len(rs),"shrunk_win_rate":p,
            "prior_strength":prior_strength,"prior_base_rate":base_rate,
            "mean_net_r":statistics.mean(rs),"mean_win_net_r":avg_win,
            "mean_loss_net_r":avg_loss,
            "shrunk_net_ev_r":p*avg_win-(1-p)*avg_loss if avg_win is not None and avg_loss is not None else None,
            "worst_trade_r":min(rs),
            "without_top_five_net_r_sum":sum(sorted(rs)[:-5]) if len(rs)>5 else None,
            "note":"Historical executed trades, not a current-regime matched analog cohort; remove-top-five is descriptive, not a rerun."}

def max_drawdown(returns):
    equity=peak=1.
    worst=0.
    for r in returns:
        valid(math.isfinite(r) and r>-1, "Invalid daily return")
        equity *= 1+r
        peak=max(peak,equity)
        worst=max(worst,1-equity/peak)
    return worst

def drawdown_bootstrap(returns, runs=1000, block=20, seed=0):
    """Circular fixed-block bootstrap of daily wallet marks, preserving some dependence.
    Not an intraday or continuous-wallet drawdown guarantee."""
    if len(returns)<max(40,block*2):
        return None
    valid(runs>0 and block>0,"Invalid bootstrap")
    rng=random.Random(seed)
    n=len(returns)
    ds=[]
    for _ in range(runs):
        sample=[]
        while len(sample)<n:
            start=rng.randrange(n)
            sample.extend(returns[(start+j)%n] for j in range(block))
        ds.append(max_drawdown(sample[:n]))
    ds.sort()
    return {"observed_daily_drawdown":max_drawdown(returns),
            "bootstrap_p95_daily_drawdown":ds[math.ceil(.95*runs)-1],
            "runs":runs,"block_days":block,"seed":seed}

def cohort_details(entries):
    """Entries ordered by fold start; reject mixed commits, data or strategy hashes."""
    if not entries:
        return None
    signature=None
    dates=[]
    returns=[]
    trades=[]
    passive={"BTC/EUR":1.,"ETH/EUR":1.}
    ids=[]
    for root,report,manifest in entries:
        sig=(manifest["commit"],manifest["strategy_sha256"],json.dumps(manifest["data"],sort_keys=True))
        if signature is None:
            signature=sig
        valid(sig==signature,"Mixed code or dataset snapshots")
        ids.append(root.name)
        trades.extend(native_trades(root,report))
        for pair in passive:
            passive[pair]*=1+float(report["benchmarks"][pair]["metrics"]["net_return"])
        with (root/"daily_returns.csv").open(newline="") as f:
            for row in csv.reader(f):
                if row[1]=="return": continue
                dates.append(row[0])
                returns.append(float(row[1]))
    valid(len(set(dates))==len(dates) and dates==sorted(dates),"Overlapping or unordered daily returns")
    return {"run_ids":ids,"trade_r":expectancy(trades),"daily_drawdown":drawdown_bootstrap(returns),
            "idealized_passive_normalized_returns":{p:v-1 for p,v in passive.items()},
            "cash_return":0,"note":"Fold-reset normalized statistics. Historical order minimums and full spread/slippage remain unresolved."}
