"""Record the free PumpPortal creation feed; no trade subscription or wallet."""
import argparse
import asyncio
import json
import time
from pathlib import Path

URL = "wss://pumpportal.fun/api/data"

async def record(output, seconds):
    import websockets
    deadline = time.monotonic() + seconds
    delay = 1
    with output.open("x", encoding="utf-8") as f:
        def write(row):
            f.write(json.dumps(row, allow_nan=False) + "\n")
            f.flush()
        while time.monotonic() < deadline:
            try:
                async with websockets.connect(URL, open_timeout=10, max_size=2**20) as ws:
                    await ws.send(json.dumps({"method": "subscribeNewToken"}))
                    delay = 1
                    while time.monotonic() < deadline:
                        try:
                            raw = await asyncio.wait_for(ws.recv(), timeout=min(20, max(.01, deadline-time.monotonic())))
                        except asyncio.TimeoutError:
                            continue
                        ts = time.time()
                        msg = json.loads(raw)
                        if isinstance(msg, dict) and msg.get("txType") == "create" and isinstance(msg.get("mint"), str):
                            write({"kind":"launch", "ts":ts, "mint":msg["mint"], "source":URL, "raw":msg})
            except (OSError, ValueError, websockets.exceptions.WebSocketException) as exc:
                write({"kind":"feed_gap", "ts":time.time(), "source":URL, "error_type":type(exc).__name__})
                await asyncio.sleep(min(delay, max(0, deadline-time.monotonic())))
                delay = min(delay*2, 60)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--seconds", type=int, default=3600)
    args = p.parse_args()
    if args.seconds <= 0: p.error("seconds must be positive")
    asyncio.run(record(args.output, args.seconds))
