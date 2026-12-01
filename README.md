# [ Grok Bot ]

Independent trading-system development workspace. The objective is a professionally engineered, unified system built on proven open-source components and independently validated research. The current repository contains imported upstream projects and an initial Freqtrade runtime; their presence does not establish operational integration.

## Repository

- [AGENTS.md](AGENTS.md): shared engineering principles for coding agents; Claude Code imports these through [CLAUDE.md](CLAUDE.md).
- [upstream/freqtrade/](upstream/freqtrade/): pinned Freqtrade 2026.11 source (GPL-3.0).
- [upstream/hypergrok-trading-desk/](upstream/hypergrok-trading-desk/): pinned HyperGrok Trading Desk source (MIT).
- [upstream/PROVENANCE.md](upstream/PROVENANCE.md): source pins, verification, licenses and update procedure.
- [bot-by-bl888m/](bot-by-bl888m/): separately imported research workflow; referenced `research.engine` and `paper/` integration are not present on main.

Keep upstream imports intact and integrate outside them through suitable interfaces. Preserve source credit and applicable license notices. See [ATTRIBUTION.md](ATTRIBUTION.md) for HyperGrok attribution.

## Docker Compose

The current Compose service uses the published Freqtrade 2026.11 image, not the vendored source. Dry-run only by default; no trading service starts automatically.

```sh
docker compose run --rm freqtrade --version
docker compose run --rm freqtrade create-userdir --userdir /freqtrade/user_data
```

Add a strategy of your choice to `user_data/strategies` before backtesting or starting trading. No strategy is supplied by the baseline. Example backtest: `docker compose run --rm freqtrade backtesting --config /freqtrade/config.json --strategy YOUR_STRATEGY` (download historical data first).

Native Python alternative: `python -m pip install -r requirements.txt` in a dedicated environment.

Research and simulation are not authorization for live orders or additional expenditure.
