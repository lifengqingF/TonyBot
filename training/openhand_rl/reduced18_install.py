"""Installation and real exposure skew experiments on the 900 ms assembly."""
from dataclasses import dataclass
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse
from .reduced18_nine_screen import FIXTURES
from .reduced18_witness import survey
from .reduced18_margin import run


@dataclass(frozen=True)
class Rig:
    offset_mm: float = 0.
    tilt: float = 0.
    transport: str = "sync"


RIGS = dict(nominal=Rig(),left=Rig(-.5),right=Rig(.5),
            steep=Rig(tilt=1.),shallow=Rig(tilt=-1.),
            skew=Rig(transport="skew"),missing=Rig(transport="missing"))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--faults",action="store_true")
    parser.add_argument("--count",type=int,default=2)
    parser.add_argument("--seed",type=int,default=20307000)
    args = parser.parse_args()
    jobs = []
    for name,rig in RIGS.items():
        if args.faults:
            if name not in ("nominal","skew","missing"):
                continue
            trials = [(20305500,"cross"),(20306420,"scale")]
        else:
            if rig.transport!="sync":
                continue
            trials = [(args.seed+i,"scale") for i in range(args.count)]
        for seed,mode in trials:
            for case in (["stackHi"] if args.faults else ["reference","stackLo","stackHi"]):
                folder = args.directory/name/case
                folder.mkdir(exist_ok=True,parents=True)
                jobs.append((folder/f"{seed}-{mode}.json",seed,mode,900,42,.675,None,None,
                             "screen",FIXTURES[case],"40",True,rig))
    with ProcessPoolExecutor(max_workers=6) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
