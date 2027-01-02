"""Admitted D5 approach comparisons, no change to MIDI clock."""
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .descent_screen import run


def jobs(out,profiles):
    for seed,age in ((20316000,"20"),(20316001,"40")):
        for weight in (46,50,54):
            for name in profiles:
                yield out,name+"_"+str(weight),seed,"reference",age,0,None,"impact"


def validation(out,profile,first=20316300):
    for seed in (first,first+1):
        for age in ("20","40"):
            for weight in (46,50,54):
                yield (out,profile+"_"+str(weight),seed,"reference",age,0,None,"impact"),None
    for name,drag in (("easy",.85),("drag",1.15)):
        yield (out,profile+"_54",first,"reference","20",0,None,"impact"),(name,0.,drag)


def execute(pair):
    job,adjustment = pair
    return run(job,adjustment=adjustment)


if __name__=="__main__":
    out = Path(sys.argv[1])
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        batch = validation(out,sys.argv[3],20316400 if sys.argv[2]=="coast" else 20316300) if sys.argv[2] in ("fresh","coast") else ((job,None) for job in jobs(out,sys.argv[2:]))
        for result in pool.map(execute,batch):
            print(result,flush=True)
