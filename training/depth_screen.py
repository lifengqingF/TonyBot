"""Isolated parameter screen using the actual duet.run controller and scoring."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse

from openhand_rl import candeur_voices as voices
from openhand_rl.candeur_duet import run

# Alternatives for existing wrist alignment, in A. Each worker has its own profile map.
PAIRS = {"center1":(.34,-.61),"center2":(.355,-.61),"center3":(.37,-.61),
         "center4":(.365,-.625),"center5":(.38,-.625)}


def trial(job):
    out,shape,seed,base = job
    voices.LIGHT[shape] = voices.ARC[shape] = PAIRS[shape]
    voices.SOFT[shape] = voices.SOFT["pin1"]
    voices.BLACK[shape] = voices.BLACK["pin1"]
    voices.VOICES[shape] = voices.VOICES["pin1"]
    return run((out,"whiteG",seed,base,shape,100,False,False,"light"))


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("--shape",nargs="+",choices=PAIRS,default=list(PAIRS))
    p.add_argument("--seed",nargs="+",type=int,default=[20313821])
    p.add_argument("--base",nargs="+",default=["reference"],choices=["reference","stackHi"])
    args = p.parse_args()
    args.out.mkdir(parents=True)
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(trial,[(args.out,k,s,b) for k in args.shape for s in args.seed for b in args.base]):
            print(result,flush=True)
