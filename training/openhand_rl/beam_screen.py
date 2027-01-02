"""Isolated non-actuating sensing trials. All drive limits retained."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sys
from .descent_screen import run


def execute(job):
    case,variant,mode = job
    return run(case,meter=variant,fairlead=mode)


def cases(out,phase):
    fixtures = {"pair":[(20316000,"20"),(20316001,"40")],"dev":[(20315800,"20")],"fresh":[(20316000,"20"),(20316001,"40")]}
    for seed,delay in fixtures[phase]:
        for variant in ("normal","partial","rough","loose","gap","withdraw"):
            for load in (("46","50","54") if variant=="normal" else ("54",)):
                yield (out,"soft48_"+load,seed,"reference",delay,0,None,"impact"),variant,("pair" if phase=="pair" else True)


if __name__=="__main__":
    out = Path(sys.argv[1])
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(execute,cases(out,sys.argv[2])):
            print(result,flush=True)
