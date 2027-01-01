"""Reproduce the fixed 2 s/beat octave validation. One file per process."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
from .reduced18_matrix import worker


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--seed",type=int,default=20293100)
    parser.add_argument("--count",type=int,default=8)
    parser.add_argument("--workers",type=int,default=3)
    args = parser.parse_args()
    if args.count<1 or args.workers<1:
        parser.error("positive count and workers required")
    args.directory.mkdir(parents=True,exist_ok=False)
    jobs = []
    for i,kind in enumerate(["scale"]*args.count+["mixed","order","overlap"]):
        dest = args.directory/f"{i:02}-{kind}.json"
        cmd = [sys.executable,"-m","openhand_rl.reduced18_octave",str(dest),
               "scale","--seed",str(args.seed+i)]
        if kind!="scale":
            cmd.extend(["--fault",kind])
        jobs.append(cmd)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(worker,jobs))
    summary = []
    for f in sorted(args.directory.glob("*.json")):
        record = json.loads(f.read_text())
        row = record["rows"][0]
        summary.append([f.name,row["passed"],row["sustained"],row["faults"],
                        row["min_gap"][0],row["peak_N"],len(row["events"])])
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()
