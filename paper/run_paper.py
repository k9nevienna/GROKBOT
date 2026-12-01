#!/usr/bin/env python3
"""Fail-closed, credential-free launcher; run in the pinned Freqtrade Python environment."""
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
STRATEGY = ROOT / "strategies" / "hlhb.py"
ENGINE = "2026.11"
CANDIDATES = {"hlhb": "4h", "K9Momentum": "1d", "K9SmaCross": "1d", "K9Donchian": "1d", "K9BL888MSqueeze": "4h"}

def candidate_config(name):
    require(name in CANDIDATES, "Unknown strategy")
    c = json.loads(CONFIG.read_text())
    validate_config(c)
    require(c["strategy"]=="hlhb", "Unexpected base config strategy")
    c.update(strategy=name, timeframe=CANDIDATES[name])
    validate_config(c)
    return c

def require(ok, message):
    if not ok:
        raise SystemExit(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def validate_config(c):
    require(isinstance(c.get("strategy"), str) and c["strategy"] in CANDIDATES, "Unknown strategy")
    required = {"dry_run": True, "dry_run_wallet": 15, "trading_mode": "spot",
        "margin_mode": "", "stake_currency": "EUR", "max_open_trades": 1,
        "strategy": c.get("strategy"), "stake_amount": "unlimited", "tradable_balance_ratio": .95,
        "position_adjustment_enable": False, "force_entry_enable": False,
        "fee": .008, "amount_reserve_percent": .05, "timeframe": CANDIDATES.get(c.get("strategy")),
        "dataformat_ohlcv": "json", "initial_state": "running"}
    require(all(type(c.get(k)) is type(v) and c[k] == v for k,v in required.items()),
            "Unsafe or unexpected paper configuration")
    allowed = set(required) | {"$schema", "fiat_display_currency", "cancel_open_orders_on_exit",
        "unfilledtimeout", "entry_pricing", "exit_pricing", "exchange", "pairlists",
        "internals"}
    require(set(c) <= allowed, "Unreviewed configuration keys")
    require(c.get("exchange") == {"name": "kraken", "key": "", "secret": "",
        "ccxt_config": {}, "ccxt_async_config": {},
        "pair_whitelist": ["BTC/EUR", "ETH/EUR"], "pair_blacklist": []},
        "Unexpected exchange settings")
    require(c.get("pairlists") == [{"method": "StaticPairList"}], "Unexpected pairlist")
    # RPC sections are optional upstream, but incomplete sections fail schema validation.
    # Reject their presence entirely in this credential-free profile.
    require(not ({"telegram", "api_server", "discord", "webhook", "external_message_consumer"} & c.keys()),
            "Unexpected remote controls")

def clean_env():
    return {k:v for k,v in os.environ.items()
            if not k.upper().startswith("FREQTRADE_") and
            k.upper() not in {"PYTHONPATH", "PYTHONHOME"}}

def snapshot(path, data):
    require(not path.is_symlink(), "Symlink at experiment snapshot")
    if path.exists():
        require(path.is_file() and path.read_bytes() == data, "Experiment already bound to different inputs")
    else:
        with path.open("xb") as f:
            f.write(data)

def checked_dir(path):
    require(not path.is_symlink(), "Unexpected symlink in runtime")
    path.mkdir(parents=True, exist_ok=True)
    require(path.is_dir(), "Runtime path is not a directory")
    return path

def review_for(runtime, hashes):
    p = runtime / "paper_review.json"
    require(p.is_file() and not p.is_symlink(), "Independent paper review missing")
    review = json.loads(p.read_text())
    require(review.get("decision") == "PAPER_ONLY" and review.get("engine_version") == ENGINE
            and all(review.get(k) == v for k,v in hashes.items()),
            "Missing or stale independent paper review")
    name = review.get("experiment_id", "")
    require(isinstance(name,str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}",name), "Invalid experiment id")
    evidence = review.get("evidence", "")
    require(isinstance(evidence,str) and bool(evidence), "Evidence path missing")
    report = runtime / evidence
    require(not Path(evidence).is_absolute() and report.resolve().is_relative_to(runtime)
            and report.is_file() and not report.is_symlink(), "Evidence must be a runtime-local file")
    require(review.get("evidence_sha256") == sha(report.read_bytes()), "Audit evidence hash mismatch")
    return name

def main():
    require(len(sys.argv) in {3,4} and sys.argv[1] in {"check","market","start"},
            "Usage: run_paper.py check|market|start RUNTIME_DIR [STRATEGY]")
    mode=sys.argv[1]
    runtime=Path(sys.argv[2]).expanduser().resolve()
    require(not runtime.is_relative_to(ROOT.parent), "Runtime must be outside repository")
    checked_dir(runtime)
    data_dir=checked_dir(runtime / "data")
    require(not any((runtime / "strategies").glob("*.py")), "Unexpected runtime strategy files")
    candidate=sys.argv[3] if len(sys.argv)==4 else "hlhb"
    c=candidate_config(candidate)
    source=ROOT/"strategies"/(candidate+".py")
    cbytes=CONFIG.read_bytes() if candidate=="hlhb" else (json.dumps(c,indent=2)+"\n").encode()
    sbytes=source.read_bytes()
    validate_config(json.loads(cbytes))
    require(not source.with_suffix(".json").exists(), "Unexpected strategy parameter override")
    require(version("freqtrade") == ENGINE, "Activate Python environment with freqtrade=="+ENGINE)
    hashes={"config_sha256":sha(cbytes),"strategy_sha256":sha(sbytes)}
    print(json.dumps({"engine_version":ENGINE,**hashes}),flush=True)
    env=clean_env()
    # Use the same interpreter for resolver, checks and execution. Isolated mode ignores PYTHONPATH.
    if mode in {"check","market"}:
        import tempfile
        with tempfile.TemporaryDirectory(dir=runtime) as d:
            cfgpath=Path(d)/"config.json"; cfgpath.write_bytes(cbytes)
            subprocess.run([sys.executable,"-I",str(ROOT/"preflight.py"),
                            str(cfgpath),str(source),str(runtime),mode],
                           cwd=runtime,env=env,check=True)
        return
    require(candidate!="K9BL888MSqueeze", "BL888M candidate is research-only until complete independent gate and risk evidence")
    name=review_for(runtime,hashes)
    import fcntl
    lock_path=runtime/"paper.lock"
    require(not lock_path.is_symlink(), "Unexpected lock symlink")
    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another guarded process is running")
        exp=checked_dir(checked_dir(runtime/"experiments")/name)
        stratdir=checked_dir(exp/"strategies")
        require(not any(p.name!=source.name for p in stratdir.glob("*.py")), "Unexpected experiment strategy")
        require(not (stratdir/source.with_suffix(".json").name).exists(), "Unexpected experiment parameter override")
        snapshot(exp/"config.json",cbytes)
        snapshot(stratdir/source.name,sbytes)
        snapshot(exp/"manifest.json",(json.dumps({"engine_version":ENGINE,**hashes},sort_keys=True)+"\n").encode())
        db=exp/"trades.sqlite"
        log=exp/"trade.log"
        require(not db.is_symlink() and not log.is_symlink(), "Unexpected database/log symlink")
        # Revalidate the actual snapshots and current market before every start.
        subprocess.run([sys.executable,"-I",str(ROOT/"preflight.py"),str(exp/"config.json"),
                        str(stratdir/source.name),str(exp),"market"],
                       cwd=exp,env=env,check=True)
        subprocess.run([sys.executable,"-I","-m","freqtrade","trade",
                        "--config",str(exp/"config.json"),"--userdir",str(exp),
                        "--dry-run","--strategy",candidate,"--strategy-path",str(stratdir),
                        "--db-url","sqlite:///"+str(db),"--logfile",str(log)],
                       cwd=exp,env=env,check=True,pass_fds=(lock.fileno(),))

if __name__=="__main__":
    main()
