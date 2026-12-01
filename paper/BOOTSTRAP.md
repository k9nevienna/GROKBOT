# Deployment runbook

Deploy only after a strategy and its independent research evidence have been supplied outside Grok. If no approved candidate is supplied, stop and report that blocker; do not launch historical research or invent a strategy.

1. Pin the K9-hypergrok checkout and use the three profiles in ROLES.md. Reuse Trade Tester and create only missing Risk Manager and Execution Trader. No legacy bootstrap or group chat is required.
2. Execution Trader uses a dedicated external runtime and Python >=3.12 environment with paper/requirements.txt. Run `paper/run_paper.py check RUNTIME STRATEGY` and `market RUNTIME STRATEGY`. Verify public data, current minima and persistence. No credentials, expenses or unrelated installation changes.
3. Risk Manager verifies the supplied evidence and exact config/strategy hashes, current feasibility and safety; create the runtime-local review as described in README.md only when technically admitted.
4. Start with `paper/run_paper.py start RUNTIME STRATEGY`. Verify process, dry-run state, ledger and data freshness. Report verified readiness and blockers through Trade Tester. See OPERATING.md for invariants.
