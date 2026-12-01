# Initial quantitative experiment: preregistration v1

Date: 2026-12-01. Initial candidate: unmodified HLHB, see strategies/NOTICE.md. This is a technical baseline, not a validated crypto edge: its source describes short-term forex trends; its exact 4h crypto adaptation has no established net return. Freeze the original parameters (including 32.11% stop-loss and 30 startup candles) for the first run. Recursive analysis may show startup instability; a changed warmup is a separately recorded variant, not a retroactive fix. Treat position stacking as disabled in this experiment.

Markets BTC/EUR and ETH/EUR, one position, EUR 15, 95% tradable balance, conservative 0.8% fee per side. Use 0.4%, 0.8%, 1.0% and 1.6% per-side cost scenarios as sensitivity (the last two combine fee and hypothetical execution stress; not observed slippage). Do not use more favorable fee assumptions to rescue a failed candidate. Use 1h detail candles where coverage is complete; 4h candles alone cannot identify intrabar execution order. Benchmarks cash and separately feasible BTC and ETH buy-and-hold, same period/wallet/fees and exchange limits.

Chronological evaluation (UTC):
- Development: 2021-01-01 to 2024-01-01 (end exclusive).
- Validation: 2024-01-01 to 2025-01-01.
- Locked historical evaluation: 2025-01-01 to 2026-10-01. This is a retrospective pseudo-holdout, not proof the upstream author never saw the data. No tuning on this interval. If results have been inspected before, mark as spent.
- Prospective test: freeze before first live observation, track at least 90 calendar days and 30 closed simulated trades if feasible; report insufficient evidence until both are met. Do not silently substitute synthetic fills during interruptions.

Use official Kraken OHLCVT archive (https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data), currently through 2026-09-30; 240 and 60 minute CSVs are available. Download only the needed dataset if practical; record URL, archive hash, pair file hash and exact coverage. A public API OHLC limit of 720 candles is not adequate for the full historical evaluation. Store data outside Git. Verify consecutive closed UTC bars, timestamp uniqueness and valid OHLCV; never fabricate bars. If a pair cannot satisfy the budget or data coverage, report the failure and preregister a separately versioned narrower universe before examining results.

Run lookahead-analysis and recursive-analysis using the development period with enough trades and a sufficiently long baseline; record that lookahead-analysis changes execution settings to detect bias, not to measure EUR 15 returns. Use Freqtrade backtesting with cache disabled, explicit fee and 1h detail where validated. Report net P&L, maximum drawdown, trade count, turnover, profit factor, expectancy with block-bootstrap interval and comparison to baselines. No performance claim from synthetic fixtures or sparse/biased results. Do not optimize the initial candidate on its holdout.

Research rationale:
- Hudson & Urquhart, Technical trading and cryptocurrencies, https://doi.org/10.1007/s10479-019-03357-1 — out-of-sample predictability was not established for Bitcoin in their study.
- Technical analysis in cryptocurrency markets: Do transaction costs and bubbles matter? (https://www.sciencedirect.com/science/article/pii/S1042443122000816) — costs and regimes affect performance.
- https://www.sciencedirect.com/science/article/abs/pii/S1057521924001509 — long-short momentum evidence is not directly transferable to a long-only microcapital spot account.
- https://www.kraken.com/at/features/fee-schedule — tier 1 0.40% maker / 0.80% taker, verified 2026-12-01.
- https://github.com/freqtrade/freqtrade/blob/2026.11/freqtrade/exchange/exchange.py — actual minimum stake logic distinguishes quote cost and base amount limits; use installed engine instead of approximating.

Status at preregistration: no market backtest run, no strategy accepted, no real capital authorized.

## Preregistered candidate extension (before first results)
Alongside HLHB, compare K9Momentum (60-day long-or-flat), K9SmaCross (20/100-day SMA), K9Donchian (20-day published close-based Donchian submodel with midpoint trailing stop). Daily candles; binary exposure, same wallet/costs, no resizing. No parameter search. The 99% emergency engine stop is a wrapper constraint, not part of the cited signal rules. Do not call these reproductions of the original multi-asset portfolios. Passive benchmark is idealized 95% exposure until historical min-order feasibility is established. Development results first; keep later windows separate. Selective official archive extraction records HTTPS part versions, CRC and CSV SHA; it does not verify the full published archive SHA. Full-archive verification remains available by manual download.
