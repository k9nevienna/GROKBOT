# K9-hypergrok

Deterministic quantitative evaluation and three-Bot paper-trading operations. Adapted from Galleon Labs' HyperGrok. No real orders, credentials, leverage or additional expenditure. Freqtrade 2026.11; EUR 15 virtual wallet, one spot position, Kraken BTC/EUR and ETH/EUR, default 0.8% fee per side.

## Research (no Grok required)

[Research CLI and workflow](research/README.md) evaluate existing strategies with genuine exchange data, frozen dates, native Freqtrade wallet histories and licensed statistical primitives. See [preregistration](paper/RESEARCH.md), [strategy provenance](paper/strategies/NOTICE.md) and [vendored code](third_party/README.md). No candidate is automatically admitted.

## Deployment (after review)

Use [SETUP.md](SETUP.md). The three Bots operate a supplied, reviewed configuration; strategy discovery/development and historical benchmarking remain outside Grok.

| Bot | Responsibility |
| --- | --- |
| [Trade Tester](agents/strategist.md) | Operations coordination and consolidated reporting |
| [Risk Manager](agents/risk-manager.md) | Evidence and paper-ledger integrity |
| [Execution Trader](agents/execution-trader.md) | Guarded Freqtrade operation |

[Execution runbook](paper/README.md), [safety contract](paper/OPERATING.md), [retired profiles](unused-bots/README.md), [inactive upstream references](legacy/README.md). CI checks the actual pinned engine, strategy adapters, data integrity and research statistics. Successful tests are not proof of trading profitability.

## BL888M strategy-miner extension

[BL888M protocol and developer-side workflow](bot-by-bl888m/README.md) defines Scout, Quant, Skeptic and Builder roles and reuses the native research engine. The new squeeze hypothesis is separate from the original frozen cohort. No automatic paper admission or real execution.
