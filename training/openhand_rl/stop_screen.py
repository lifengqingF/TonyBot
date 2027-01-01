"""Matched packet faults on C4/F4/G4. Scheduling is evaluator-only."""
import argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .reduced18_nine_screen import latency
from .reduced18_margin import run
from .route_screen import fixture
from .semantic_stop import STOPS


def cases(seed,delay,phases):
    schedule = latency(delay,seed,3.25)
    receipts = [t+schedule(t) for t in range(0,5000,20)]
    for note,digit in ((550,"thumb"),(3250,"thumb"),(4150,"index")):
        selected = set()
        for phase in phases:
            stamp = min(receipts,key=lambda x:abs(x-note-phase))
            if stamp in selected or abs(stamp-note)>200:
                raise ValueError("duplicate receipt or unsupported phase")
            selected.add(stamp)
            yield stamp,digit


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--base",choices=("reference","stackHi","stackLo"),default="reference")
    p.add_argument("--delay",choices=("20","40","jitter"),default="20")
    p.add_argument("--rgb",action="store_true")
    p.add_argument("--phases",type=int,nargs="+",default=[-50,-10,30,110])
    p.add_argument("--profiles",choices=STOPS,nargs="+",default=["observe","stage2"])
    p.add_argument("--workers",type=int,default=4)
    args = p.parse_args()
    jobs = []
    caps = [.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)]
    for drop in cases(args.seed,args.delay,args.phases):
        for design in args.profiles:
            jobs.append((args.out/f"{design}-{drop[0]}.json",args.seed,"scale",900,42,.675,
                         None,None,"screen",fixture(design,args.base),args.delay,True,None,True,True,
                         "rgb" if args.rgb else "direct",None,False,drop,"cable",True,caps))
    args.out.mkdir(parents=True,exist_ok=False)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
