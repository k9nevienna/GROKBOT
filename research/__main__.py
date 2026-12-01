import argparse
import json
import sys
from pathlib import Path
from paper.run_paper import CANDIDATES
from .engine import FEES, PERIODS, run
def main():
    if len(sys.argv)>1 and sys.argv[1]=="compare":
        from .compare import compare
        p=argparse.ArgumentParser(description="Compare retained runs")
        p.add_argument("period",choices=PERIODS);p.add_argument("--fee",type=float,choices=FEES,default=.008);p.add_argument("--output",type=Path,required=True)
        a=p.parse_args(sys.argv[2:])
        print(json.dumps(compare(a.output,a.period,a.fee),allow_nan=False))
        return
    parser=argparse.ArgumentParser(description="K9 historical evaluation (no exchange writes)")
    parser.add_argument("strategy",choices=CANDIDATES)
    parser.add_argument("period",choices=PERIODS)
    parser.add_argument("--fee",type=float,choices=FEES,default=.008)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--audit",action="store_true",help="Run native bias diagnostics on development data")
    a=parser.parse_args()
    root,report=run(a.strategy,a.period,a.fee,a.data,a.output,a.audit)
    print(json.dumps({"run":str(root),"report":report},allow_nan=False))
if __name__=="__main__": main()
