"""Offline seven-stage Pump.fun research pipeline. No network, signer or exchange writes."""
import argparse
import json
import math
from collections import Counter
from pathlib import Path

GATES = ("RUG", "BUNDLE", "WHALES", "HEAT")
MAX_AGE = 30  # research hypothesis; seconds
MAX_SNIPER = 0.20
MAX_DEV = 0.25
MIN_WHALES = 3
MIN_HEAT = 3.0
LIQUIDITY_DROP = 0.20  # research hypothesis, not a guaranteed exit
STOP_LOSS = 0.10      # screenshot shows SL -10%; not a guarantee
TAKE_PROFIT = 1.20    # upstream historical default; hypothesis


def number(value, lower=0, upper=math.inf):
    return (type(value) in (int, float) and math.isfinite(value)
            and lower <= value <= upper)


def fresh(obj, now):
    return (isinstance(obj, dict) and number(obj.get("asof"))
            and 0 <= now - obj["asof"] <= MAX_AGE
            and isinstance(obj.get("source"), str) and bool(obj["source"].strip()))


def rug(e):
    if e.get("mint_revoked") is not True: return "mint authority not proven revoked"
    if e.get("freeze_revoked") is not True: return "freeze authority not proven revoked"
    # Bonding-curve reserves are not DEX LP tokens; require a venue-specific proof.
    if e.get("liquidity_protected") is not True: return "liquidity protection unproven"
    if e.get("sell_simulation_ok") is not True: return "sell simulation absent or failed"
    if e.get("unsafe_extensions") is not False: return "token extensions unknown or unsafe"
    return None


def bundle(e):
    for key, limit in (("sniper_share", MAX_SNIPER), ("dev_share", MAX_DEV)):
        value = e.get(key)
        if not number(value, 0, 1): return key + " unknown"
        if value >= limit: return key + " at or above threshold"
    if e.get("coordinated_bundles") is not False: return "bundle evidence missing or positive"
    return None


def whales(e):
    wallets = e.get("wallets")
    if not isinstance(wallets, list): return "wallet evidence missing"
    clusters = set()
    addresses = set()
    for w in wallets:
        if not isinstance(w, dict): continue
        a, c = w.get("address"), w.get("cluster")
        if (isinstance(a, str) and a and isinstance(c, str) and c
                and w.get("qualified_before_observation") is True
                and w.get("holding_now") is True and a not in addresses):
            addresses.add(a)
            clusters.add(c)
    if len(clusters) < MIN_WHALES: return "fewer than three independent qualified holders"
    return None


def heat(e):
    a, b = e.get("organic_volume_5m"), e.get("organic_volume_previous_5m")
    if not number(a) or not number(b) or b <= 0: return "organic baseline missing or zero"
    if e.get("wash_screen_complete") is not True: return "wash-trade screening incomplete"
    if e.get("window_seconds") != 300: return "incorrect volume window"
    if a < MIN_HEAT * b: return "volume below 3x baseline"
    return None


CHECKS = (rug, bundle, whales, heat)


def screen(event):
    """Return only evaluated stages; no downstream pass after a failure."""
    now = event["ts"]
    evidence = event.get("gates")
    result = []
    for name, check in zip(GATES, CHECKS):
        e = evidence.get(name) if isinstance(evidence, dict) else None
        reason = check(e) if fresh(e, now) else "missing/stale/future/unsourced evidence"
        result.append({"gate": name, "go": reason is None, "reason": reason})
        if reason is not None: break
    return result


def quote(event):
    q = event.get("quote")
    if not fresh(q, event["ts"]): return None
    if not number(q.get("bid")) or not number(q.get("ask")): return None
    if not 0 < q["bid"] <= q["ask"]: return None
    if q.get("currency") != "USD": return None
    if not number(q.get("liquidity_usd")) or q["liquidity_usd"] <= 0: return None
    # Size-specific executable quotes required, not token last prices.
    if not number(q.get("max_notional_usd")) or q["max_notional_usd"] <= 0: return None
    return q


class Replay:
    def __init__(self, cash=100.0, stake=2.0, fee=0.01):
        if not number(cash) or cash <= 0 or not number(stake) or not 0 < stake <= cash:
            raise ValueError("invalid virtual capital")
        if not number(fee, 0, 0.99): raise ValueError("invalid fee")
        self.initial, self.cash, self.stake, self.fee = cash, cash, stake, fee
        self.positions, self.seen, self.launches = {}, set(), {}
        self.closed, self.events = [], []
        self.last_ts = -1
        self.counts = Counter()
        self.halted = False

    def log(self, event, kind, **fields):
        self.events.append(dict(ts=event["ts"], mint=event["mint"], kind=kind, **fields))

    def process(self, event):
        ts, mint = event.get("ts"), event.get("mint")
        if not number(ts) or ts < self.last_ts: raise ValueError("nonchronological/invalid event")
        kind = event.get("kind")
        if kind == "feed_gap":
            self.last_ts = ts
            self.halted = True
            self.counts["FEED_GAP"] += 1
            self.events.append(dict(ts=ts, kind="feed_gap", reason="incomplete observation; no new entries"))
            return
        if not isinstance(mint, str) or not mint.strip(): raise ValueError("missing mint")
        if kind not in ("launch", "candidate", "tick"): raise ValueError("unknown event kind")
        self.last_ts = ts
        if mint in self.positions:
            self.exit_guard(event)
        if kind == "launch":
            if mint not in self.launches:
                self.launches[mint] = ts
                self.counts["SCOUT"] += 1
            return
        if kind != "candidate" or mint in self.seen: return
        if mint not in self.launches: raise ValueError("candidate without recorded launch")
        if ts - self.launches[mint] < 600:
            self.log(event, "deferred", reason="two complete five-minute windows required")
            return
        self.seen.add(mint)
        self.counts["SCREENED"] += 1
        results = screen(event)
        self.log(event, "screen", gates=results)
        if len(results) != 4 or not all(r["go"] for r in results):
            self.counts["KILL_" + results[-1]["gate"]] += 1
            return
        self.counts["FOUR_GO"] += 1
        q = quote(event)
        if (self.halted or len(self.positions) >= 1 or self.cash < self.stake
                or q is None or q["max_notional_usd"] < self.stake
                or q["liquidity_usd"] < 10 * self.stake):
            self.counts["NO_PAPER_ENTRY"] += 1
            self.log(event, "no_paper_entry", reason="halt/capital/exposure/quote constraint")
            return
        # CHIEF records a hypothetical fill, never an actual execution.
        units = self.stake * (1 - self.fee) / q["ask"]
        self.cash -= self.stake
        self.positions[mint] = dict(units=units, cost=self.stake,
                                    entry_liquidity=q["liquidity_usd"], pending_exit=None)
        self.log(event, "paper_entry", units=units, cost=self.stake, source=q["source"])

    def exit_guard(self, event):
        p = self.positions[event["mint"]]
        q = quote(event)
        risk = event.get("exit_risk")
        if not fresh(risk, event["ts"]):
            p["pending_exit"] = p["pending_exit"] or "exit evidence unavailable"
        elif any(risk.get(k) is not False for k in ("lp_unlock", "insider_dump", "authority_change")):
            p["pending_exit"] = p["pending_exit"] or "risk alert or unknown"
        if q is None:
            p["pending_exit"] = p["pending_exit"] or "quote unavailable"
            self.log(event, "exit_unfilled", reason=p["pending_exit"])
            return
        gross = p["units"] * q["bid"]
        net = gross * (1 - self.fee)
        pnl = net / p["cost"] - 1
        if q["liquidity_usd"] <= p["entry_liquidity"] * (1 - LIQUIDITY_DROP):
            p["pending_exit"] = p["pending_exit"] or "liquidity drop"
        if pnl <= -STOP_LOSS or pnl >= TAKE_PROFIT:
            p["pending_exit"] = p["pending_exit"] or ("stop loss" if pnl < 0 else "take profit")
        if not p["pending_exit"]: return
        if q["max_notional_usd"] < gross:
            self.log(event, "exit_unfilled", reason="insufficient quoted capacity")
            return
        self.cash += net
        trade = dict(mint=event["mint"], cost=p["cost"], proceeds=net,
                     pnl=net-p["cost"], reason=p["pending_exit"])
        self.closed.append(trade)
        del self.positions[event["mint"]]
        self.log(event, "paper_exit", source=q["source"], **{k:v for k,v in trade.items() if k != "mint"})
        if sum(t["pnl"] for t in self.closed) <= -0.05 * self.initial:
            self.halted = True

    def report(self):
        return dict(mode="offline_hypothetical_quote_replay", initial_cash=self.initial,
                    cash=self.cash, realized_pnl=sum(t["pnl"] for t in self.closed),
                    unresolved_positions=self.positions, closed=self.closed,
                    counts=dict(self.counts), halted=self.halted, events=self.events,
                    unscreened_launches=len(self.launches)-len(self.seen))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="chronological normalized JSONL evidence")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    import hashlib
    raw = args.dataset.read_bytes()
    replay = Replay()
    for line in raw.splitlines():
        if line.strip(): replay.process(json.loads(line))
    report = replay.report()
    report["dataset_sha256"] = hashlib.sha256(raw).hexdigest()
    report["engine_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
