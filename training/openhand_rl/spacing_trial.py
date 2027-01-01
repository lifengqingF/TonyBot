"""Reproducible spacing screens. Fixture information stays in the evaluator."""
from pathlib import Path
import argparse
from concurrent.futures import ProcessPoolExecutor
from .reduced18_install import FIXTURES,RIGS,run

MOUNTS = tuple(k for k,v in RIGS.items() if v.transport=="sync")
CASES = ("reference","stackLo","stackHi")


def plan(batch):
    if batch in ("early","reserve"):
        first = 20308200 if batch=="early" else 20308300
        for case in CASES:
            for i in range(2):
                yield first+i,"cross","nominal",case,"early"
    elif batch=="pilot":
        for seed,mount,case in [(20307000,"right","stackLo"),(20307100,"left","stackHi"),
                                (20307100,"nominal","stackHi"),(20307000,"steep","stackLo")]:
            yield seed,"scale",mount,case,"40"
        for mount in ("missing","nominal"):
            yield 20305500,"cross",mount,"stackHi","40"
    elif batch=="backup":
        for mount in ("nominal","missing","skew"):
            for seed,mode in [(20305500,"cross"),(20306420,"scale")]:
                yield seed,mode,mount,"stackHi","40"
    else:
        first = dict(mount=20308000,jitter=20308100,stop=20308200)[batch]
        for delay in dict(mount=["40"],jitter=["jitter"],
                          stop=["startup","early","press","hold","release"])[batch]:
            for mount in (MOUNTS if batch=="mount" else ["nominal"]):
                for case in CASES:
                    for seed in range(first,first+(4 if batch=="jitter" else 2)):
                        yield seed,"cross" if batch=="stop" else "scale",mount,case,delay


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("batch",choices=["pilot","backup","mount","jitter","stop","early","reserve"])
    args = parser.parse_args()
    jobs = []
    args.directory.mkdir(parents=True,exist_ok=False)
    for seed,mode,mount,case,delay in plan(args.batch):
        folder = args.directory/(delay if args.batch in ("stop","early","reserve") else mount)/case
        folder.mkdir(parents=True,exist_ok=True)
        jobs.append((folder/f"{seed}-{mode}.json",seed,mode,900,42,.675,"thumb_loss" if args.batch=="backup" else None,None,
                     "screen",FIXTURES[case],delay,True,RIGS[mount],True,True))
    with ProcessPoolExecutor(max_workers=6) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
