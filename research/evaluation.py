"""Evaluate validated daily wallet returns using pinned upstream mathematical primitives."""
from pathlib import Path
import sys
import math
import numpy as np
import pandas as pd

VENDOR=Path(__file__).resolve().parents[1]/"third_party/cryptobt/src"
sys.path.insert(0,str(VENDOR))
from cryptobt import metrics, stats

def validate_returns(returns):
    r=pd.Series(returns,dtype=float)
    if not isinstance(r.index,pd.DatetimeIndex) or r.index.tz is None or len(r)<2:
        raise ValueError("Need at least two UTC daily returns")
    if not r.index.equals(pd.date_range(r.index[0],periods=len(r),freq="1D",tz="UTC")):
        raise ValueError("Missing or duplicate days")
    if not np.isfinite(r.to_numpy()).all() or (r<=-1).any():
        raise ValueError("Nonfinite returns or insolvent wallet")
    return r

def finite(value):
    if isinstance(value,dict): return {k:finite(v) for k,v in value.items()}
    if isinstance(value,(float,np.floating)): return float(value) if math.isfinite(value) else None
    if isinstance(value,np.integer): return int(value)
    return value

def summarize(returns,n_boot=1000):
    r=validate_returns(returns)
    result=metrics.summary(r)
    result["net_return"]=float(np.prod(1+r)-1)
    if len(r)>=40 and r.std()>0:
        ci=stats.bootstrap_ci(r,n_boot=n_boot,mean_block=20,seed=0)
        result["bootstrap_ci"]=ci.to_dict(orient="index")
    else:
        result["bootstrap_ci"]=None
    return finite(result)

def paired(strategy,benchmark,n_boot=1000):
    a,b=validate_returns(strategy),validate_returns(benchmark)
    if not a.index.equals(b.index): raise ValueError("Benchmark calendar mismatch")
    if len(a)<40 or a.std()==0 or b.std()==0: return None
    # Upstream tail frequency is descriptive, not a calibrated null-test p-value.
    ia=stats.stationary_bootstrap_indices(len(a),n_boot,20,seed=0)
    av,bv=a.to_numpy(),b.to_numpy()
    diffs=np.array([metrics.sharpe(av[i])-metrics.sharpe(bv[i]) for i in ia])
    good=diffs[np.isfinite(diffs)]
    if len(good)<.9*n_boot: return None
    return finite({"observed_diff":metrics.sharpe(av)-metrics.sharpe(bv),
                   "ci_low":np.quantile(good,.025),"ci_high":np.quantile(good,.975),
                   "resampled_nonpositive_fraction":np.mean(good<=0),
                   "valid_resamples":len(good),"requested_resamples":n_boot,"n_days":len(a)})

def deflated(returns,trial_sharpes):
    r=validate_returns(returns)
    s=np.asarray(trial_sharpes,dtype=float)
    if len(r)<40 or len(s)<2 or not np.isfinite(s).all() or np.std(s,ddof=1)==0 or r.std()==0:
        return None
    # Trial Sharpes must be unannualized, calculated on the identical evaluation calendar.
    return finite(stats.deflated_sharpe(r,s,len(s)))
