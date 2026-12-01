# K9-hypergrok — paper-trading profile

A three-Bot adaptation of HyperGrok for deterministic Freqtrade simulation. Upstream is retained unchanged on main; this profile does not use the seven-Bot bootstrap.

## Start in Grok Bot
Create or reuse one Bot named Trade Tester. Send:
> Set up K9-hypergrok from my fork's k9-hypergrok branch. Follow paper/BOOTSTRAP.md, paper/ROLES.md and paper/OPERATING.md only. Create at most the three named Bots; remain strictly paper-only. Complete the independent setup and report verified results in one receipt.

## Runtime
Use a dedicated persistent directory outside the public repository. All commands below assume cwd is repo root and Freqtrade is installed and on PATH. The launcher checks config and strips FREQTRADE environment overrides; never use an existing authenticated configuration.

```sh
python3 paper/run_paper.py check /workspace/k9-paper-runtime
freqtrade download-data --config paper/config.json --userdir /workspace/k9-paper-runtime --pairs BTC/EUR ETH/EUR --timeframes 4h --dl-trades
freqtrade backtesting --config paper/config.json --userdir /workspace/k9-paper-runtime --strategy-path paper/strategies --strategy hlhb --timerange START-END
freqtrade lookahead-analysis --config paper/config.json --userdir /workspace/k9-paper-runtime --strategy-path paper/strategies --strategy hlhb --timerange START-END
freqtrade recursive-analysis --config paper/config.json --userdir /workspace/k9-paper-runtime --strategy-path paper/strategies --strategy hlhb --timerange START-END
```
Replace START-END with preregistered YYYYMMDD-YYYYMMDD dates. Confirm installed CLI flags, sanitize FREQTRADE_* environment overrides for every invocation and capture actual outputs. Kraken's public candle endpoint has limited history, so use supported trade data/official archives if necessary and verify coverage. Backtest fee and slippage assumptions separately; exchange minimums and stop-loss reserve can make EUR 15 infeasible. Do not alter the budget to force fills. The bundled strategy is a GPL-3.0 candidate, not an endorsement; its original stop-loss is large and its signals may be sparse. Keep rejected experiments.

The Risk Manager writes `paper_review.json` in the runtime directory after independent review:
```json
{"decision":"PAPER_ONLY","experiment_id":"hlhb-v1","config_sha256":"<actual hash>","strategy_sha256":"<actual hash>","evidence":"<actual audit report path and verdict>"}
```
The launcher prints hashes at check time. Then:
```sh
python3 paper/run_paper.py start /workspace/k9-paper-runtime
```
Run in foreground under an appropriate process supervisor only after checking runtime persistence; do not assume hibernation is safe. One process per experiment; distinct SQLite database. Review is a workflow guard, not privilege isolation. FreqUI is optional and disabled until safe localhost-only setup is verified.

References: https://www.freqtrade.io/en/stable/configuration/ ; https://www.freqtrade.io/en/stable/lookahead-analysis/ ; https://www.freqtrade.io/en/stable/recursive-analysis/ . No live orders, keys, expenses or guarantee of returns.
