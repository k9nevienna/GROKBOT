# K9-hypergrok

Three-agent autonomous crypto **paper-trading** research desk, adapted from Galleon Labs' MIT-licensed HyperGrok. No real orders, exchange credentials, leverage, or additional expenses. Freqtrade handles deterministic simulation; agents handle research, audit and operations. Starting wallet: EUR 15, one spot position, Kraken EUR pairs, subject to market minimums.

## Install

Create one Grok Bot named **Trade Tester** and send:

> Set up K9-hypergrok from the main branch of my GitHub fork (currently https://github.com/k9nevienna/hypergrok-trading-desk). Follow root SETUP.md and paper/BOOTSTRAP.md. Reuse Trade Tester and create only Risk Manager and Execution Trader. Run the preflight, validate the initial strategy, and start guarded paper trading if technically admitted. No real orders, keys, expenses, group chats or additional Bots. Return one consolidated receipt.

## Architecture

| Bot | Responsibility |
| --- | --- |
| [Trade Tester](agents/strategist.md) | Strategy, market and research analysis, coordination, only regular contact |
| [Risk Manager](agents/risk-manager.md) | Independent validation, risk review, performance audit |
| [Execution Trader](agents/execution-trader.md) | Freqtrade dry-run installation, monitoring and recovery |

- [Setup](SETUP.md) and [operating contract](paper/OPERATING.md)
- [Freqtrade config, commands and review gate](paper/README.md)
- [Four retired profiles](unused-bots/README.md) and [inactive upstream references](legacy/README.md)
- [Third-party strategy notice](paper/strategies/NOTICE.md)

`python3 -m unittest discover -s tests -v` checks profile and simulated launch constraints offline. Deployment and profitability require separate evidence. The included HLHB candidate is unmodified and not proven profitable. No promise of returns. Upstream license and attribution are preserved.
