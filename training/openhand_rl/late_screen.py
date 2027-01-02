"""Fixed split G5 and coastA, opt-in D5 late support."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
from .descent_screen import run


def batch(out,group,profile):
    start = {"ablate":20316500,"match":20316500,"fresh":20316600}[group]
    for seed in (start,start+1):
        for delay in ("20","40"):
            for g in (46,54,50):
                if group=="ablate" and (g==50 or delay!=("20" if seed==start else "40")):
                    continue
                yield (out,"coastA_"+str(g),seed,"reference",delay,0,None,"impact"),profile,None
    if group=="fresh":
        for name,drag in (("easy",.85),("drag",1.15)):
            yield (out,"coastA_54",start,"reference","20",0,None,"impact"),profile,(name,0.,drag)


def execute(args):
    job,profile,adjustment = args
    return run(job,adjustment=adjustment,little="split",carry=profile)


if __name__=="__main__":
    out = Path(sys.argv[1])
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(execute,batch(out,*sys.argv[2:])):
            print(result,flush=True)
