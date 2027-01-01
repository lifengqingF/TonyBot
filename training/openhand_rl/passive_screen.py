"""Paired passive hardware study. Common frozen thumb14 motor policy."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .semantic_passive import hardware,DESIGNS
from .semantic_braking import sweep
from .semantic_mass import VARIANTS
from .reduced18_margin import run

if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--designs",nargs="+",default=list(DESIGNS),choices=list(DESIGNS)+list(VARIANTS))
    p.add_argument("--fixture",choices=["reference","stackLo","stackHi"],default="reference")
    p.add_argument("--workers",type=int,default=6)
    p.add_argument("--start",type=int,default=-55)
    p.add_argument("--end",type=int,default=-15)
    p.add_argument("--full",action="store_true")
    p.add_argument("--loss",type=int,nargs="+")
    args = p.parse_args()
    args.directory.mkdir(parents=True,exist_ok=False)
    if args.full:
        jobs = [(args.directory/f"{name}-{stamp}.json",args.seed,"scale",900,42,.675,
                 None,None,"screen",hardware(args.fixture,name),"20",True,None,True,True,
                 "direct",None,False,(stamp,"thumb" if stamp<1000 else "index") if stamp else None,
                 "thumb14") for name in args.designs for stamp in (args.loss or [0])]
    else:
        jobs = [(args.directory,args.seed,"thumb14",n,args.start,args.end,320,args.fixture,name)
                for name in args.designs for n in (60,62)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(run if args.full else sweep,jobs):
            print(result,flush=True)
