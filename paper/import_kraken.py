#!/usr/bin/env python3
"""Convert official Kraken OHLCVT CSVs to Freqtrade's spot JSON format, rejecting gaps."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re

def sha(data):
    return hashlib.sha256(data).hexdigest()

def day(s):
    return int(datetime.strptime(s,"%Y%m%d").replace(tzinfo=timezone.utc).timestamp())

def convert(source, dest, pair, minutes, start, end):
    if pair not in {"BTC/EUR","ETH/EUR"} or minutes not in {60,240,1440} or start>=end:
        raise ValueError("Unsupported pair, interval or time range")
    if start%(minutes*60) or end%(minutes*60):
        raise ValueError("Unaligned interval")
    # Reject mislabeled official CSVs: Kraken historically names BTC XBT.
    prefix="(?:XBT|BTC)" if pair=="BTC/EUR" else "ETH"
    if not re.fullmatch(prefix+"EUR_"+str(minutes)+r"\.csv",source.name,re.I):
        raise ValueError("Source filename does not match expected Kraken pair/timeframe")
    rows={}
    raw=source.read_bytes()
    for r in csv.reader(raw.decode("utf-8-sig").splitlines()):
        if len(r)!=7: raise ValueError("Expected 7 OHLCVT columns")
        t=int(r[0])
        if not start<=t<end: continue
        if t in rows or t%(minutes*60): raise ValueError("Duplicate or misaligned candle")
        o,h,l,c,v=map(float,r[1:6]); trades=int(r[6])
        if not all(math.isfinite(x) for x in (o,h,l,c,v)) or not (0<l<=min(o,c)<=max(o,c)<=h and v>=0 and trades>=0):
            raise ValueError("Invalid OHLCVT candle")
        rows[t]=[t*1000,o,h,l,c,v]
    expected=range(start,end,minutes*60)
    missing=[t for t in expected if t not in rows]
    if missing: raise ValueError(f"{len(missing)} missing bars; first timestamp {missing[0]}")
    if len(rows)!=len(expected): raise ValueError("Unexpected candle count")
    dest.mkdir(parents=True,exist_ok=True)
    name=pair.replace("/","_")+"-"+("1d" if minutes==1440 else str(minutes//60)+"h")+".json"
    target=dest/name
    data=(json.dumps([rows[t] for t in expected],allow_nan=False)+"\n").encode()
    record={"source_file":source.name,"source_sha256":sha(raw),"output_file":name,
            "output_sha256":sha(data),"pair":pair,"minutes":minutes,"start":start,"end_exclusive":end,
            "rows":len(rows),"coverage":"complete","source_authenticity":"caller must verify official archive provenance"}
    manifest=target.with_suffix(".manifest.json")
    if target.exists() or manifest.exists(): raise FileExistsError("Preserve existing data bundle; use a new directory")
    with target.open("xb") as f: f.write(data)
    with manifest.open("x") as f: json.dump(record,f,indent=2)
    return record

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("dest",type=Path)
    p.add_argument("--pair",required=True);p.add_argument("--minutes",required=True,type=int)
    p.add_argument("--start",required=True,type=day);p.add_argument("--end",required=True,type=day)
    a=p.parse_args()
    print(json.dumps(convert(a.source,a.dest,a.pair,a.minutes,a.start,a.end),indent=2))
