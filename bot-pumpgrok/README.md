# Pump.fun seven-stage research experiment

Independent of the Kraken/Freqtrade desk. Simulation only: no Grok deployment, keys, live orders, subscriptions or additional spending. The seven roles are deterministic stages, not seven installed Grok seats.

## Source and implementation
- SCOUT: free launch-feed recorder; deduplicates launches in replay.
- RUG: revoked mint/freeze authorities, venue-specific liquidity protection, sell simulation and safe extensions.
- BUNDLE: reject coordinated bundles, sniper share >=20%, creator share >=25%.
- WHALES: three distinct independent clusters, prequalified before the observation, still holding.
- HEAT: organic volume at least 3x the preceding five-minute window; both windows complete.
- CHIEF: four GO verdicts required; one virtual position, $100 virtual starting capital, $2 notional, quote capacity and depth constraints.
- EXIT: monitor subsequent quote/risk ticks, liquidity decline, stop and profit thresholds. A missing sell quote is an unresolved position, not a successful exit.

The post and screenshot are recorded in [source notes](SOURCE.md). [Archived upstream documents](upstream/pumpgrok-sources.json) are pinned to PumpGrok f52d252dfc1c0a410be1b2304ab9095b42512b5e and separately licensed under [AGPL-3.0](upstream/LICENSE). They are reference material only; never load their live execution or setup instructions. The current upstream is a ten-seat desk, not the advertised seven-seat system. Its previous MIT screening engine was https://github.com/zostaff/grokbot-pumpgrok/tree/409e74c905faa0e9de42e918efe2c604f206856e (historical pin; dry-run, live executor stub). The original upstream repository is archived separately under upstream/PumpGrok when the pinned import completes; do not execute or import it into the experiment. See upstream/IMPORT.md.

## Run
From repository root, offline tests:
    python -m unittest discover -s bot-pumpgrok -p 'test_*.py'

Free discovery recorder (optional, outside Grok; install websockets in a local virtual environment):
    python -m pip install websockets==15.0.1
    python bot-pumpgrok/scout.py --seconds 3600 --output /tmp/pump-launches.jsonl

Offline replay, with actual normalized evidence supplied by an independent data adapter:
    python bot-pumpgrok/pipeline.py /path/to/evidence.jsonl --output /path/to/result.json

Input events sorted by UNIX UTC observation timestamp (seconds). Launch: kind=launch, mint, ts. Candidate: kind=candidate, same mint, ts >= launch + 600 seconds, gates map (RUG/BUNDLE/WHALES/HEAT), optional quote. Every gate and quote has asof (observation timestamp) and source (evidence identifier); required fields are in pipeline.py and test_pipeline.py. Tick: kind=tick, mint, ts, quote, exit_risk (lp_unlock, insider_dump, authority_change plus asof/source). Quotes require bid, ask, liquidity_usd, max_notional_usd, currency=USD. Feed gaps halt entries. Synthetic tests are not market evidence. Output uses exclusive creation, dataset and engine hashes, gate rejection reasons, hypothetical fills, unresolved positions and realized simulated P&L.

## Evidence gaps / research admission
The collector captures launch messages only. Required live adapters are NOT implemented: validated Solana authority and venue-specific liquidity checks, sell simulation, wallet clustering and point-in-time profitable-wallet labels, organic trade volume, and size-specific Jupiter quotes/ticks. No fabricated defaults or fallback passes. PumpPortal creation and migration subscriptions are free; trade data is metered since May 2026 (https://pumpportal.fun/fees/). Public Solana RPC is rate-limited (https://solana.com/developers/docs/rpc/http/gettokenlargestaccounts); Jupiter keyless quote limits are documented at https://developers.jup.ag/. Do not activate any paid API or assume all launches will be captured. Raw provider claims must be independently validated before normalizing; a source string alone is not proof.

The 30-second freshness, 20% liquidity decline, $2 notional, 1% fee/side, 10% stop, 120% take-profit, one-position cap and 5% cumulative realized-loss halt are research hypotheses/limits, not verified post settings. Two complete five-minute windows deliberately delay screening. Quote replay has no transaction confirmation or realistic execution latency; no P&L inference without historical evidence, out-of-sample evaluation, complete coverage and conservative execution modeling. No connection to the deployed three-bot paper account. Do not promote automatically.
