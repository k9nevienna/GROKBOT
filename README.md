# K9 Freqtrade

Minimal Freqtrade 2026.11 baseline. No custom strategies, Grok agents or external trading frameworks. Dry-run only by default; no credentials included.

## Docker Compose

```sh
docker compose run --rm freqtrade --version
docker compose run --rm freqtrade create-userdir --userdir /freqtrade/user_data
```

Add a strategy of your choice to `user_data/strategies` before backtesting or starting trading. No strategy is supplied and no trading service starts automatically. Example backtest: `docker compose run --rm freqtrade backtesting --config /freqtrade/config.json --strategy YOUR_STRATEGY` (download historical data first).

Native Python alternative: `python -m pip install -r requirements.txt` in a dedicated environment.
