# Paper specification captured by the lab

Implementation target: *Catching Crypto Trends: A Tactical Approach for Bitcoin and Altcoins* by Zarattini, Pagani, and Barbon.

Core directional model:

- long-only;
- Donchian boundaries are based on **daily closes**;
- horizons: `5, 10, 20, 30, 60, 90, 150, 250, 360` days;
- an inactive submodel enters on the upper Donchian boundary;
- on entry, its trailing stop is initialized at the Donchian midpoint;
- while active, that trailing stop can only stay flat or move upward;
- the nine submodels are equally combined.

Risk sizing:

- 90-day realized close-to-close volatility;
- annual target volatility: 25%;
- paper-like per-submodel/sleeve exposure cap: 2x;
- signal changes resize immediately;
- volatility-only resizing is suppressed unless the requested adjustment exceeds 20% of
  the **current holding**; a 20-percentage-point interpretation remains an explicit
  sensitivity because the crypto paper does not write the denominator formula.

Cross-sectional universe:

- at least 365 days of history;
- exclude stablecoins, wrapped tokens and collectible/NFT assets;
- trailing 30-day median daily volume >= USD 2m for eligibility;
- among eligible assets, formal Section 7.1 ranks by median daily trading volume over the **formation calendar month** and retains Top-B for the subsequent month;
- select Top-B for the **subsequent** month;
- equal `1/B` capital sleeves; when fewer than B qualify, unused sleeves remain cash;
- emergency removal if 30-day median volume falls below USD 1m or median daily price change falls below 0.5% (this lab interprets the latter as median absolute daily percentage change and flags it as a sensitivity caveat).

Costs:

- default 10 bps per traded notional;
- turnover is summed by asset, so a sale in one coin cannot cancel a purchase in another.

Timing invariant:

`PnL_t = position_{t-1} * return_t`.

Signals observed at close `t` can only affect the end-of-day position for future returns. This is regression-tested to prevent look-ahead.

Portfolio accounting is reported in two forms rather than selected after seeing results:

- `paper_stream` follows Section 7's independent per-asset return-stream formulation;
- `execution_sleeve` carries explicit sleeve wealth, risky positions, turnover, and costs.

The research engine is authoritative for both. The Freqtrade adapter is not part of the
paper specification.

## Paper-table caveat

The paper's printed BTC Combo MAR values are internally inconsistent with its stated `CAGR / MaxDrawdown` definition in some tables. The lab therefore validates against CAGR, volatility, Sharpe, Sortino, drawdown, alpha and beta, rather than forcing code to match a suspicious printed MAR number.

## Paper-internal ranking ambiguity

Formal Section 7.1 says the filtered set is ranked by median daily trading volume **during the same (formation) month**. Figure 5 describes Top-20 selection using **trailing 30-day trading volume**. The primary replication follows the formal Section 7 rule; `--ranking-volume-mode trailing_30d` is frozen in advance as a sensitivity, not selected after seeing results.
