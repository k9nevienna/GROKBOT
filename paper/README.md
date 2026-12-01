# K9-hypergrok execution and research

The default profile is three Bots, paper-only. Read BOOTSTRAP.md and OPERATING.md; historical research is external. Only a pinned, dedicated Freqtrade 2026.11 environment is supported initially (Python >=3.12). Do not use a credential-bearing Freqtrade instance.

```sh
python3 -m venv /workspace/k9-paper-venv
. /workspace/k9-paper-venv/bin/activate
python -m pip install -r paper/requirements.txt
python -m pip check
python paper/run_paper.py check /workspace/k9-paper-runtime
python paper/run_paper.py market /workspace/k9-paper-runtime
```

Check uses the actual Freqtrade resolver, config validation, and synthetic candles to test indicator execution. Market uses public exchange data and Freqtrade's own minimum stake calculation; it is an initial-balance check, not a guarantee of any fill. Record source UTC time, dependencies and outputs. No account or keys. Python and the engine must run in the same environment. No existing authenticated installation is modified.

## Historical test (developer-side only; not a Grok task)

Prefer the unified [research CLI](../research/README.md).

Preregistered dates and cost model are in RESEARCH.md. Prefer official Kraken OHLCVT archives, including 240 and 60 minute CSVs for the two pairs. Download the necessary files, verify archive provenance and hash, extract the required pair CSVs safely, and import the window including warmup (e.g. 20201001 through 20261001). Example:

```sh
python paper/import_kraken.py /path/to/XBTEUR_240.csv /workspace/k9-paper-runtime/data/kraken --pair BTC/EUR --minutes 240 --start 20201001 --end 20261001
```

Repeat for ETH and 60-minute files. A gap is a blocker for that claimed window, not a reason to synthesize prices. Verify output hashes. If no archive can be obtained, use supported exchange trade-history download with explicit coverage; never claim an untested period. All commands from checkout root using same venv, sanitized environment (remove FREQTRADE_* and PYTHONPATH/PYTHONHOME).

```sh
python -I -m freqtrade backtesting --config paper/config.json --userdir /workspace/k9-paper-runtime --strategy-path paper/strategies --strategy hlhb --timerange 20210101-20240101 --timeframe-detail 1h --cache none
python -I -m freqtrade lookahead-analysis --config paper/config.json --userdir /workspace/k9-paper-runtime --strategy-path paper/strategies --strategy hlhb --timerange 20210101-20240101
python -I -m freqtrade recursive-analysis --config paper/config.json --userdir /workspace/k9-paper-runtime --strategy-path paper/strategies --strategy hlhb --timerange 20210101-20240101 --startup-candle 30 100 200 400
```

The example is development only. Use separate frozen chronological windows and cost-sensitivity runs; record all outputs and baseline comparisons. Bias checks are not profitability tests. Pin dependency inventory and dataset hashes. No position stacking. Never use live trades, credentials or testnet.

## Review and launch

The Risk Manager creates a real evidence report in the persistent runtime, independently checks engine, inputs and market-data results, then writes paper_review.json:

```json
{"decision":"PAPER_ONLY","engine_version":"2026.11","experiment_id":"hlhb-v1","config_sha256":"<actual hash>","strategy_sha256":"<actual hash>","evidence":"audit.md","evidence_sha256":"<actual audit file hash>"}
```

Launcher check with the same approved strategy name prints hashes. Supported launch names are hlhb, K9Momentum, K9SmaCross, K9Donchian. K9BL888MSqueeze is available for research and preflight only; start is blocked. The name is not an approval. Evidence path must be relative to runtime. Approval is for technical observation, not profitability. Then:

```sh
python paper/run_paper.py start /workspace/k9-paper-runtime APPROVED_STRATEGY
```

The guarded launcher snapshots exact inputs per experiment, checks the review and public minimums again, then starts the engine with a unique persistent SQLite database and log in experiments/<id>/. One runtime lock, including the child process. Do not remove the lock or reset a ledger. A changed input under an existing id is rejected. Verify child process, effective dry-run state, logs and data freshness before claiming deployment. Record process gaps and recovery; cloud hibernation may break uptime. FreqUI remains disabled until safe dedicated localhost configuration is separately implemented and validated. No guarantee of returns.
