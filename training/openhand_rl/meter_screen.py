"""Paired diagnostic negatives never count as musical trials."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .descent_screen import run


def execute(pair):
    job,variant = pair
    return run(job,meter=variant)


def cases(out,phase):
    for seed,delay in {"negative":[(20315800,"20")],"dev":[(20315800,"20")],"fresh":[(20315900,"20"),(20315901,"40")]}[phase]:
        for variant in (("withdraw",) if phase=="negative" else ("normal","gap","rough","loose","withdraw")):
            for load in (("46","50","54") if variant=="normal" else ("54",)):
                yield (out,"soft48_"+load,seed,"reference",delay,0,None,"impact"),variant


if __name__=="__main__":
    out = Path(sys.argv[1])
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(execute,cases(out,sys.argv[2])):
            print(result,flush=True)
