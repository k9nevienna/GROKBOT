# BL888M +EV Strategy Miner (K9 integration)
Source: user-provided "Grok Bot +EV Strategy Miner: Setup Prompt", page 1/2. Page 2 was not supplied. This is a separate, developer-side research workflow, not authorization to deploy or a claim of edge. The screenshot specifies a discovery and evaluation framework, not a fully specified trading algorithm.

## Operation
The four logical roles Scout, Quant, Skeptic and Builder are defined in bots/. They run outside paid Grok discovery; the existing Trade Tester, Risk Manager and Execution Trader continue to operate only independently reviewed paper candidates. Do not start Grok to do historical strategy discovery. Reuse Freqtrade and the licensed cryptobt/cctlab primitives through the existing candidates, not a second order engine.

Copy config.example.json to an external runtime, fill the outstanding answers and review the mandate. Keep market data and generated files outside Git. Only the existing EUR 15 Kraken spot configuration is eligible for the K9 launcher: BTC/EUR, ETH/EUR, no shorts, leverage, credentials, real orders, extra expenses or automatic admission. Other research markets and costs require separately validated data and execution models; they are not silently mapped to Kraken.

From repository root, pinned paper/requirements.txt environment:
```sh
python bot-by-bl888m/miner.py plan --config /path/to/config.json --output /path/to/miner-runtime
python bot-by-bl888m/miner.py scout --config /path/to/config.json --data /path/to/kraken --output /path/to/miner-runtime
python bot-by-bl888m/miner.py backtest --config /path/to/config.json --data /path/to/kraken --output /path/to/miner-runtime
python bot-by-bl888m/miner.py brief --config /path/to/config.json --output /path/to/miner-runtime
```
Plan creates a frozen 12-month development / 3-month OOS rolling schedule (quarterly rolls). Backtest uses native Freqtrade for one preregistered candidate, at 0.8% and 1.6% per-side cost scenarios; no parameter tuning. It consumes validated real market data only. Repeated invocation reuses successful content-addressed artifacts if they match the frozen manifest; failed runs are retained. The scout uses closed bars and reports market anomalies, not an entry signal or win probability. Omit --data for a fresh credential-free public Kraken CCXT scan; historical data remains separate. A gap/stale dataset blocks a current setup. Use official Kraken archive acquisition in research/README.md; CDN 403 must not be bypassed. The screenshot's daily 50-variant ceiling is a maximum, not a target. Do not burn agent usage on exhaustive AI calls.

The brief is deliberately fail-closed. Automated evidence includes OOS count, normalized return under base and doubled fees, idealized passive/cash comparison, net realized R statistics, top-five-removal descriptive sensitivity, and daily block-bootstrap drawdown stress. Bias diagnostics, verified reason, risk-normalized analogs, neighboring parameter/market/regime tests, randomized same-exit controls, multiple-testing correction, drawdown simulation and current-regime fit must be independently computed and attached before a candidate can be assessed as A+. Current implementation does not automate every one of these measurements; it cannot emit A+ or generate paper tickets. See protocol.md for the exact remaining measurement contracts. This is intentional rather than fabricating a gate pass.

K9BL888MSqueeze is an explicit new hypothesis, not a strategy copied from the screenshot: 4h volatility compression followed by close breakout, fixed 8% emergency stop, 16% ROI target, prior 10-bar low exit. Parameters are provisional, frozen before results. It is registered in the existing research and guard interfaces; original four-candidate DSR cohort stays unchanged. No historical results yet; the guarded launcher explicitly blocks starting this research-only candidate pending complete gate and risk evidence.

Tests: `python -m unittest discover -s bot-by-bl888m/tests -v`. The new module does not schedule a cloud task or spend funds by itself.
