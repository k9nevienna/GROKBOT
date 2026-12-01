"""Compare same-period, same-cost runs; no automatic strategy promotion."""
import json
from pathlib import Path
import pandas as pd
import numpy as np
from paper.run_paper import CANDIDATES
from .evaluation import deflated, validate_returns, finite

def compare(output,period,fee):
    cohort={}
    for path in sorted(output.glob("*/report.json")):
        report=json.loads(path.read_text())
        if report["period"]!=period or report["fee"]!=fee: continue
        name=report["strategy"]
        if name in cohort: raise ValueError("Ambiguous duplicate trial: "+name)
        manifest=json.loads((path.parent/"manifest.json").read_text())
        r=pd.read_csv(path.parent/"daily_returns.csv",index_col=0)
        returns=pd.Series(r["return"].to_numpy(),index=pd.to_datetime(r.index,utc=True))
        cohort[name]=(report,manifest,validate_returns(returns))
    if not cohort: raise ValueError("No matching runs")
    first=next(iter(cohort.values()))
    first_sources={x["file"]:x["sha256"] for x in first[1]["data"]}
    for _,manifest,r in cohort.values():
        sources={x["file"]:x["sha256"] for x in manifest["data"]}
        common=set(sources)&set(first_sources)
        if manifest["commit"]!=first[1]["commit"] or not r.index.equals(first[2].index) or any(sources[x]!=first_sources[x] for x in common):
            raise ValueError("Non-comparable trial inputs")
    trial_srs=[float(r.mean()/r.std(ddof=1)) if r.std(ddof=1)>0 else float("nan") for _,_,r in cohort.values()]
    complete=set(cohort)=={"hlhb","K9Momentum","K9SmaCross","K9Donchian"}
    results=[]
    for name,(report,_,r) in cohort.items():
        results.append({"strategy":name,"net_pnl":report["net_pnl"],"trade_count":report["trade_count"],"metrics":report["metrics"],"deflated_sharpe_exploratory":deflated(r,trial_srs) if complete else None,"bias_audit":report["bias_audit"]})
    return finite({"period":period,"fee":fee,"observed_trials":len(cohort),"complete_registered_cohort":complete,"results":results,"note":"Exploratory DSR for this declared cohort only; correlated trials and prior published search are not fully accounted for. No admission."})
