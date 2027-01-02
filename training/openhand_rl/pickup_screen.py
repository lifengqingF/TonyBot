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


if __name__=="__main__":
    out = Path(sys.argv[1])
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(run,jobs(out,sys.argv[2:])):
            print(result,flush=True)
