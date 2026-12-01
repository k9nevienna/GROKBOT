# GROKBOT

Independent trading-system development workspace. The objective is a professionally engineered, unified system built on proven open-source components and independently validated research. The current repository contains imported upstream projects and an initial Freqtrade runtime; their presence does not establish operational integration.

## Repository

- [AGENTS.md](AGENTS.md): shared engineering principles for coding agents, mirrored byte-for-byte in [CLAUDE.md](CLAUDE.md).
- [upstream/freqtrade/](upstream/freqtrade/): pinned Freqtrade 2026.11 source (GPL-3.0).
- [upstream/hypergrok-trading-desk/](upstream/hypergrok-trading-desk/): pinned HyperGrok Trading Desk source (MIT).
- [upstream/PROVENANCE.md](upstream/PROVENANCE.md): source pins, verification, licenses and update procedure.
- [bot-by-bl888m/](bot-by-bl888m/): BL888M strategy-miner research workflow (Scout, Quant, Skeptic, Builder roles); its `K9BL888MSqueeze` hypothesis is research-only and blocked from launch.
- [paper/](paper/): guarded Freqtrade dry-run launcher, configuration and strategy adapters; see [paper/README.md](paper/README.md) and [paper/OPERATING.md](paper/OPERATING.md).
- [research/](research/): pinned-engine backtest, bias-audit and cohort-comparison tooling used by paper candidates and BL888M.
- [agents/](agents/) and [skills/](skills/): the three paper-only operator profiles (no exchange writes) and their skills.
- [third_party/](third_party/): pinned MIT signal sources (cryptobt, cctlab) embedded by the strategy adapters, with licenses.
- [tests/](tests/): launcher, profile, data-import and research checks; CI in [.github/workflows/](.github/workflows/).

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
