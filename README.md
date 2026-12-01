# K9-hypergrok — Freqtrade

Freqtrade 2026.11 paper trading and historical strategy evaluation. No real orders or credentials. Existing configuration uses Kraken spot, EUR 15 virtual wallet, BTC/EUR and ETH/EUR.

## Setup

Install Python 3.12 or newer in a dedicated virtual environment and run `python -m pip install -r paper/requirements.txt` followed by `python -m pip check`.

See [paper trading](paper/README.md) and [historical research](research/README.md). The guarded launcher requires a manually prepared independent evidence review before dry-run execution. No Grok agents are required.

Vendored statistical and strategy primitives are retained solely for Freqtrade research and attribution; they are not independent trading bots. See [third-party notices](third_party/README.md) and [attribution](ATTRIBUTION.md).
