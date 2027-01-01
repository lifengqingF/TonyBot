"""Scheduled identity loss at exact packet receipts, independent physics audit."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .reduced18_margin import run
from .reduced18_nine_screen import FIXTURES
from .reduced18_octave_policy import DIGIT


def audit(row):
    at = row["abort"]
    if at is None or row["passed"] or row["late_contacts"]:
        return False
    if set(row["faults"])-{"identity","unready","sequence","no_under","timing","hold"}:
        return False
    return not (any(c[0]*.0005>at for c in row["contacts"]) or
                any(e["type"]=="key_on" and e["time_s"]>at+1e-9 for e in row["events"]))


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--base",action="store_true")
    p.add_argument("--workers",type=int,default=6)
    p.add_argument("--notes",type=int,nargs="+",default=list(range(8)))
    p.add_argument("--offsets",type=int,nargs="+")
    p.add_argument("--optics",choices=["minus","plus"])
    p.add_argument("--cases",nargs="+",choices=list(FIXTURES),default=["reference"])
    p.add_argument("--delays",nargs="+",choices=["20","40","jitter"],default=["20"])
    p.add_argument("--providers",nargs="+",choices=["direct","rgb"],default=["direct"])
    p.add_argument("--braking",choices=["original","fast","gentle","split","soft","thumb14"])
    args = p.parse_args()
    beat = 900 if args.braking else 800
    drops = [None]
    if args.offsets:
        if args.delays!=["20"] or any((550+t)%20 for t in args.offsets):
            p.error("loss must hit a 20 ms packet receipt")
        drops = [(550+beat*j+t,DIGIT[j]) for j in args.notes for t in args.offsets]
    args.out.mkdir(parents=True,exist_ok=False)
    jobs = [(args.out/f"{kind}-{case}-{delay}-{i:02}.json",args.seed,"scale",beat,42,.675,
             None,None,"screen",FIXTURES[case],delay,True,None,True,True,kind,args.optics,
             not args.base and not args.braking,drop,args.braking)
            for kind in args.providers for case in args.cases for delay in args.delays
            for i,drop in enumerate(drops)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            row = json.loads(job[0].read_text())["rows"][0]
            print(job[0],result,job[-1],audit(row) if job[-1] else row["sustained"],flush=True)
