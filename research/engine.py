"""Bounded Freqtrade experiment runner. Never calls trade or hyperopt."""
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import hashlib
import io
import json
import subprocess
import sys
import zipfile
import numpy as np
import pandas as pd
from paper import run_paper as guard
from .evaluation import summarize, paired, finite, stats

PERIODS={"development":("20210101","20240101"),"validation":("20240101","20250101"),"historical":("20250101","20261001")}
FEES=(.004,.008,.01,.016)
MINUTES={"1h":60,"4h":240,"1d":1440}
WARMUP={"hlhb":30,"K9Momentum":61,"K9SmaCross":100,"K9Donchian":20,"K9BL888MSqueeze":125}

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def day(s): return int(datetime.strptime(s,"%Y%m%d").replace(tzinfo=timezone.utc).timestamp())
def save(path,data):
    with path.open("x") as f: json.dump(finite(data),f,indent=2,allow_nan=False)

def verify_data(directory,pair,timeframe,lo,hi):
    p=directory/(pair.replace("/","_")+"-"+timeframe+".json")
    m=json.loads(p.with_suffix(".manifest.json").read_text())
    step=MINUTES[timeframe]*60
    if (m["pair"],m["minutes"],m["output_sha256"])!=(pair,MINUTES[timeframe],digest(p)):
        raise ValueError("Data manifest mismatch: "+str(p))
    rows=json.loads(p.read_text())
    expected=list(range(m["start"]*1000,m["end_exclusive"]*1000,step*1000))
    if m["start"]>lo or m["end_exclusive"]<hi or len(rows)!=m["rows"] or [r[0] for r in rows]!=expected:
        raise ValueError("Incomplete data coverage: "+str(p))
    for r in rows:
        if len(r)!=6 or not all(np.isfinite(r)) or not (0<r[3]<=min(r[1],r[4])<=max(r[1],r[4])<=r[2] and r[5]>=0):
            raise ValueError("Invalid candle: "+str(p))
    return {"file":p.name,"sha256":digest(p),"manifest_sha256":digest(p.with_suffix(".manifest.json")),"source_sha256":m["source_sha256"],"source_authenticity":m.get("source_authenticity","unknown")}

def wallet_returns(archive,strategy,start,end,timeframe):
    """Use main-candle opening wallet captures plus final liquidated balance.
    Freqtrade skips the first candle and closes remaining trades at the last candle.
    Daily samples are midnight marks, not intraday high-water marks.
    """
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        base=archive.stem
        result=json.loads(z.read(base+".json"))["strategy"][strategy]
        wallet=pd.read_feather(io.BytesIO(z.read(base+"_"+strategy+"_wallet.feather")))
    if result["backtest_start_ts"]!=start*1000 or result["backtest_end_ts"]!=(end-MINUTES[timeframe]*60)*1000:
        raise ValueError("Engine evaluated different dates than declared")
    if wallet.empty or not {"date","currency","rate","balance"}<=set(wallet.columns):
        raise ValueError("Missing wallet evidence")
    wallet["date"]=pd.to_datetime(wallet["date"],utc=True)
    if wallet.duplicated(["date","currency"]).any() or not np.isfinite(wallet[["rate","balance"]]).all().all():
        raise ValueError("Ambiguous wallet captures")
    equity=(wallet["rate"]*wallet["balance"]).groupby(wallet["date"]).sum()
    index=pd.date_range(pd.Timestamp(start,unit="s",tz="UTC"),pd.Timestamp(end,unit="s",tz="UTC"),freq="1D")
    daily=equity.reindex(index)
    daily.iloc[0]=15.0
    daily.iloc[-1]=float(result["final_balance"])
    if daily.isna().any() or (daily<=0).any(): raise ValueError("Incomplete or insolvent daily wallet history")
    return daily.pct_change(fill_method=None).iloc[1:],result

def passive(directory,pair,start,end,fee):
    rows=json.loads((directory/(pair.replace("/","_")+"-1h.json")).read_text())
    prices=pd.Series({pd.Timestamp(r[0],unit="ms",tz="UTC"):r[1] for r in rows})
    index=pd.date_range(pd.Timestamp(start,unit="s",tz="UTC"),pd.Timestamp(end,unit="s",tz="UTC"),freq="1D")
    marks=prices.reindex(index)
    # Use last hourly close for terminal mark; same notional and fee convention.
    last=next(r[4] for r in reversed(rows) if r[0]==(end-3600)*1000)
    marks.iloc[-1]=last
    equity=.75+14.25/(1+fee)*marks/marks.iloc[0]
    equity.iloc[0]=15
    equity.iloc[-1]=.75+(equity.iloc[-1]-.75)*(1-fee)
    return equity.pct_change(fill_method=None).iloc[1:]

def run(strategy,period,fee,data,output,audit=False,*,window=None,reuse=False):
    if version("freqtrade")!=guard.ENGINE: raise RuntimeError("Pinned Freqtrade required")
    if fee not in FEES: raise ValueError("Unregistered fee")
    if audit and period!="development": raise ValueError("Bias diagnostics use development only")
    cfg=guard.candidate_config(strategy)
    if window is not None:
        if strategy!="K9BL888MSqueeze" or audit or not period.startswith("bl888m-") or len(window)!=2 or not period.endswith("-"+window[0]+"-"+window[1]):
            raise ValueError("Unregistered custom window")
        start,end=map(day,window)
        if not day("20210101")<=start<end<=day("20261001"): raise ValueError("Outside BL888M window")
    else:
        start,end=map(day,PERIODS[period])
    tf=cfg["timeframe"]
    lo=start-WARMUP[strategy]*MINUTES[tf]*60
    data=data.resolve(); output=output.resolve()
    if output.is_relative_to(guard.ROOT.parent): raise ValueError("Output must be outside checkout")
    inputs=[verify_data(data,p,t,lo if t==tf else start,end) for p in cfg["exchange"]["pair_whitelist"] for t in (tf,"1h")]
    source=guard.ROOT/"strategies"/(strategy+".py")
    if source.with_suffix(".json").exists(): raise ValueError("Unexpected parameter override")
    commit=subprocess.check_output(["git","-C",str(guard.ROOT.parent),"rev-parse","HEAD"],text=True).strip()
    if subprocess.check_output(["git","-C",str(guard.ROOT.parent),"status","--porcelain"],text=True).strip(): raise ValueError("Commit research code before running")
    manifest={"commit":commit,"strategy":strategy,"strategy_sha256":digest(source),"config":cfg,"period":period,"start":start,"end_exclusive":end,"fee":fee,"data":inputs,"engine":guard.ENGINE,"audit_requested":audit}
    runid=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()[:20]
    runroot=output/runid
    if reuse and runroot.exists():
        if json.loads((runroot/"manifest.json").read_text())!=manifest: raise ValueError("Stored manifest mismatch")
        report=json.loads((runroot/"report.json").read_text())
        archives=list((runroot/"results").glob("*.zip"))
        if len(archives)!=1 or digest(archives[0])!=report["archive_sha256"]: raise ValueError("Stored archive mismatch")
        return runroot,report
    runroot.mkdir(parents=True,exist_ok=False)
    save(runroot/"manifest.json",manifest)
    save(runroot/"config.json",cfg)
    strat=runroot/"strategies";strat.mkdir()
    (strat/source.name).write_bytes(source.read_bytes())
    (runroot/"userdir").mkdir()
    (runroot/"results").mkdir()
    env=guard.clean_env()
    (runroot/"dependencies.txt").write_text(subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True,env=env))
    common=[sys.executable,"-I","-m","freqtrade"]
    args=["--config",str(runroot/"config.json"),"--userdir",str(runroot/"userdir"),"--datadir",str(data),"--strategy-path",str(strat),"--strategy",strategy,"--timerange",f"{start}-{end-1}"]
    def execute(command,extra):
        with (runroot/(command+".log")).open("x") as log:
            subprocess.run(common+[command]+args+extra,env=env,cwd=runroot,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
    try:
        execute("backtesting",["--cache","none","--export","trades","--backtest-directory",str(runroot/"results"),"--fee",str(fee),"--timeframe-detail","1h"])
        archives=list((runroot/"results").glob("*.zip"))
        if len(archives)!=1: raise ValueError("Expected exactly one native backtest archive")
        r,native=wallet_returns(archives[0],strategy,start,end,tf)
        r.to_csv(runroot/"daily_returns.csv",header=["return"])
        baselines={}
        for pair in cfg["exchange"]["pair_whitelist"]:
            b=passive(data,pair,start,end,fee)
            baselines[pair]={"metrics":summarize(b),"comparison":paired(r,b),"feasibility":"historical minimums not established"}
        audit_results={"lookahead":"NOT_RUN","recursive":"NOT_RUN"}
        if audit:
            audit_results=run_bias_audit(execute,runroot,strategy,fee)
        profits=np.array([t["profit_abs"] for t in native["trades"]],dtype=float)
        expectancy_ci=None
        if len(profits)>=30 and np.isfinite(profits).all():
            inds=stats.stationary_bootstrap_indices(len(profits),1000,5,seed=0)
            expectancy_ci=np.quantile(profits[inds].mean(axis=1),[.025,.975]).tolist()
        report={"status":"EVALUATED_NOT_ADMITTED","strategy":strategy,"period":period,"fee":fee,"metrics":summarize(r),"trade_count":native["total_trades"],"final_balance":native["final_balance"],"net_pnl":native["profit_total_abs"],"profit_factor":native["profit_factor"] if (profits<0).any() else None,"expectancy_eur":native["expectancy"] if len(profits) else None,"expectancy_ci_eur":expectancy_ci,"total_trade_volume_eur":native["total_volume"],"cash_return":0,"benchmarks":baselines,"archive_sha256":digest(archives[0]),"bias_audit":audit_results,"historical_limits":"unknown"}
        save(runroot/"report.json",report)
    except BaseException as e:
        save(runroot/"failure.json",{"status":"FAILED","error":str(e)})
        raise
    return runroot,report

def run_bias_audit(execute,root,strategy,fee):
    result={"lookahead":"INCONCLUSIVE","recursive":"INCONCLUSIVE"}
    csv=root/"lookahead.csv"
    try:
        execute("lookahead-analysis",["--minimum-trade-amount","20","--targeted-trade-amount","30","--lookahead-analysis-exportfilename",str(csv),"--fee",str(fee)])
        if csv.is_file():
            rows=pd.read_csv(csv)
            rows=rows.loc[rows["strategy"]==strategy]
            if len(rows)==1 and int(rows.iloc[0]["total_signals"])>20:
                flag=str(rows.iloc[0]["has_bias"]).lower()
                if flag in {"true","false"}:
                    result["lookahead"]="BIAS_DETECTED" if flag=="true" else "NO_BIAS_DETECTED_IN_TEST"
    except (subprocess.SubprocessError,ValueError,KeyError,OSError) as exc:
        result["lookahead_error"]=str(exc)
    try:
        execute("recursive-analysis",["--startup-candle",*map(str,sorted(set([WARMUP[strategy],100,200,400])))])
        result["recursive"]="OUTPUT_REQUIRES_REVIEW"
    except (subprocess.SubprocessError,ValueError,OSError) as exc:
        result["recursive_error"]=str(exc)
    return result
