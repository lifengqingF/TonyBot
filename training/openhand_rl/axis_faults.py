"""Pair arbitrary receipt-time identity losses with the same stackLo optical stream."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .reduced18_nine_screen import latency
from .reduced18_octave_policy import DIGIT
from .route_screen import fixture,PROFILES
from .reduced18_margin import run


def cases(seed):
    deliver = latency("jitter",seed,3.25)
    receipts = [(t,t+deliver(t)) for t in range(0,7000,20)]
    for i,digit in enumerate(DIGIT):
        onset = 550+i*900
        for lead in (50,10):
            capture,ms = min(receipts,key=lambda x:abs(x[1]-onset+lead))
            assert capture<ms<onset
            yield (ms,digit)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--profiles",nargs="+",default=["trim25","lateral"])
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    caps = [.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)]
    jobs = []
    for drop in cases(args.seed):
        for profile in args.profiles:
            name = profile if profile in PROFILES or profile.startswith("rollback") or profile in ("settle","ease","fill","blend") else "reel_4.4_1_"+profile
            jobs.append((args.out/f"{name}-{drop[0]}.json",args.seed,"scale",900,42,.675,
                         None,None,"screen",fixture(name,"stackLo"),"jitter",True,None,True,True,
                         "direct",None,False,drop,"cable",True,caps))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
