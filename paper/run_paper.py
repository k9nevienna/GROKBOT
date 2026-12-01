#!/usr/bin/env python3
"""Constrained launcher for the fixed, credential-free paper profile."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
STRATEGY = ROOT / "strategies" / "hlhb.py"

def require(ok, message):
    if not ok:
        raise SystemExit(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    require(len(sys.argv) == 3 and sys.argv[1] in {"check", "start"},
            "Usage: run_paper.py check|start RUNTIME_DIR")
    mode = sys.argv[1]
    runtime = Path(sys.argv[2]).expanduser().resolve()
    require(not runtime.is_relative_to(ROOT.parent), "Runtime must be outside repository")
    runtime.mkdir(parents=True, exist_ok=True)
    (runtime / "strategies").mkdir(exist_ok=True)
    (runtime / "logs").mkdir(exist_ok=True)
    cfg = json.loads(CONFIG.read_text())
    require(cfg.get("dry_run") is True and cfg.get("dry_run_wallet") == 15
            and cfg.get("trading_mode") == "spot" and not cfg.get("margin_mode")
            and cfg.get("stake_currency") == "EUR" and cfg.get("max_open_trades") == 1
            and cfg.get("strategy") == "hlhb" and cfg.get("stake_amount") == "unlimited"
            and cfg.get("tradable_balance_ratio") == 0.95
            and cfg.get("position_adjustment_enable") is False
            and cfg.get("force_entry_enable") is False
            and not cfg.get("add_config_files") and not cfg.get("db_url"),
            "Unsafe or unexpected paper configuration")
    ex = cfg.get("exchange", {})
    require(ex == {"name": "kraken", "key": "", "secret": "",
                   "ccxt_config": {}, "ccxt_async_config": {},
                   "pair_whitelist": ["BTC/EUR", "ETH/EUR"], "pair_blacklist": []},
            "Unexpected exchange settings")
    require(cfg.get("api_server", {}).get("enabled") is False and
            cfg.get("telegram", {}).get("enabled") is False, "Unexpected remote controls")
    require(not (runtime / "strategies" / "hlhb.py").exists(),
            "Ambiguous strategy in runtime directory")
    require(not (STRATEGY.with_suffix(".json")).exists(), "Unexpected strategy parameter override")
    exe = shutil.which("freqtrade")
    require(exe, "Freqtrade not found in PATH")
    hashes = {"config_sha256": sha(CONFIG), "strategy_sha256": sha(STRATEGY)}
    print(json.dumps(hashes), flush=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("FREQTRADE_")}
    base = ["--config", str(CONFIG), "--userdir", str(runtime)]
    if mode == "check":
        subprocess.run([exe, "--version"], env=env, cwd=runtime, check=True)
        subprocess.run([exe, "list-strategies", *base, "--strategy-path", str(STRATEGY.parent)],
                       env=env, cwd=runtime, check=True)
        return
    review = json.loads((runtime / "paper_review.json").read_text())
    require(review.get("decision") == "PAPER_ONLY" and
            all(review.get(k) == v for k, v in hashes.items()) and
            isinstance(review.get("evidence"), str) and bool(review["evidence"].strip()),
            "Missing or stale independent paper review")
    name = review.get("experiment_id", "")
    require(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", name), "Invalid experiment id")
    # Advisory local lock held throughout subprocess lifetime (Linux Grok cloud).
    import fcntl
    with (runtime / "paper.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another guarded process is running")
        db = runtime / (name + ".sqlite")
        subprocess.run([exe, "trade", *base, "--dry-run", "--strategy", "hlhb",
                        "--strategy-path", str(STRATEGY.parent), "--db-url", "sqlite:///" + str(db),
                        "--logfile", str(runtime / "logs" / (name + ".log"))],
                       cwd=runtime, env=env, check=True)

if __name__ == "__main__":
    main()
