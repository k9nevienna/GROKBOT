import argparse
import json
from pathlib import Path
from paper.run_paper import CANDIDATES
from .engine import FEES, PERIODS, run
def main():
    parser=argparse.ArgumentParser(description="K9 historical evaluation (no exchange writes)")
    parser.add_argument("strategy",choices=CANDIDATES)
    parser.add_argument("period",choices=PERIODS)
    parser.add_argument("--fee",type=float,choices=FEES,default=.008)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    root,report=run(a.strategy,a.period,a.fee,a.data,a.output)
    print(json.dumps({"run":str(root),"report":report},allow_nan=False))
if __name__=="__main__": main()
