# Source-derived research protocol (page 1)
## Mandate and intake
Ask once, numbered: (1) lab name, markets, current data sources; (2) paper capital, risk/trade, daily loss and drawdown halt; (3) timezone and morning brief time; (4) report destination; (5) preferred timeframes and daily trade count; (6) number of morning setups (1–3); (7) maximum simulated leverage and shorts; (8) experience. Do not download data or write strategy research code on behalf of the operating bots before answers 1–4. This implementation was explicitly requested by the repository owner; it does not fill their unanswered operating limits. Existing K9 policy overrides conflicting example markets, fees and leverage.

## Pipeline
Scout evening: refresh data and anomalies -> scan.md. Ideas early night: mechanism and named losing side -> ideas.md. Rules: exact entry/exit/stop/size -> strategies/. Quant: chronological >=4 years, fees, spread, slippage and funding as applicable -> backtests/. Skeptic: stress and reject -> killed.md. Rank: current regime -> shortlist.md. Brief: evidence, invalidation and alerts -> brief.md. Schedule in configured timezone, log UTC; 08:00/20:00 scan and after >3x normal range. No need for repeated LLM calls. Limit 50 logged variants/day; count all attempted hypotheses/parameters, not just survivors.

## Data
Use free public exchange REST/WebSocket and CCXT where supported; official Binance spot/futures candles/trades/funding and Hyperliquid public endpoints only for separately approved research markets. Hyperliquid recent candles have limited historical coverage; persist history. For stocks/ETFs, unofficial yfinance is research-only, not decision grade. Macro: FRED, official BLS/Fed calendars. Ideas: SSRN, arXiv q-fin, DefiLlama, token unlock calendars, open-source libraries (retest independently). Log URL, retrieval time UTC, hashes, coverage and point-in-time universe including delisted instruments. Never use incomplete candles, synthetic prices, forward-filled missing observations, future information, paid data or influencer signals. Log duplicates, gaps, zero volume and bad prints; fail on ambiguous data. Historical order book, funding, liquidation, open interest, and cross-venue observations are not present in the existing Kraken OHLCVT archive; no proxy is labelled as the missing quantity.

## Seven gates
| Gate | Required evidence / pass condition |
|---|---|
| Reason | Explicit falsifiable mechanism and losing side written before seeing results. |
| Costs | Realistic fee/spread/slippage/funding model; positive OOS after twice modeled costs. Current K9 fee stress alone is insufficient for unmeasured spread/slippage. |
| Out of sample | 12-month development, next 3 months test, walk forward; aggregate OOS profitable. Freeze each fold before test. |
| Robustness | +/-20% parameter perturbations, other eligible assets and bull/bear/range regimes, delayed entry one bar, remove top 5 trades; no isolated cliff; report all variants. |
| Luck | Monte Carlo trade sequence / dependence-aware bootstrap; worst 5% drawdown within configured limit, deflated Sharpe across all logged variants. |
| Baseline | Beat feasible buy-and-hold and matched random entries with same exit/stop/cost rules; cash benchmark also retained. |
| Sample | >=100 OOS closed trades (>=50 only for explicitly preregistered slow systems). No inference from sparse cases. |

Read at least 20 real trades and plot survivors before human review. Fee assumptions from screenshot (0.10% spot, 0.05% perp per side) are examples, not Kraken's current configured conservative 0.8%. Record actual execution assumptions. No leverage/shorting in K9.

## Current candidate card
Asset, long/short, situation, count of real point-in-time analogs, base rate, shrunk win probability, mean winning R, mean losing R, costs R, net EV R, confidence and invalidation. Use entry-to-initial-stop as R; no double deduction of costs. EV = p*avg_win_R - (1-p)*avg_loss_R - costs_R if wins/losses are gross. Require >0.15R, >=50 analogs, compare to no trade. Analog families: funding extremes, liquidation flushes, volatility squeezes, OI divergence, cross-venue gaps, momentum leaders, event days. Report unavailable inputs rather than guessing. Estimate current regime only with data available at the scan time. The executable scout is limited to OHLCV anomalies; no fabricated funding/OI.

## Score and reports
Evidence 0–4; fit 0–3; trade quality 0–3 (2R reward/risk, explicit stop and liquidity). A+ means >=8/10 AND all seven gates, current analog EV threshold and risk constraints. At most configured 1–3 setups; none is valid. Include worst case, backtest IDs, win rate, average R and expectancy. Research memo: idea, who pays, gates, OOS count, net return, max drawdown, avg R, invalidation. Morning sheet: date, regime, tested/survived/sent, top setup, skeptic rejection reason, decision needed. Paper ticket: side, asset, entry, stop, target, size, strategy, EV, P(win), score, mode PAPER. Until all evidence is present, emit NO TRADE; never create a review token or fabricate results.
