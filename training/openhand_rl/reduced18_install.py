"""Installation and real exposure skew experiments on the 900 ms assembly."""
from dataclasses import dataclass
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse
from .reduced18_nine_screen import FIXTURES,Screen
from .reduced18_visual_policy import ramp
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


class Lead(Screen):
    """Advance thumb opposition only for lag measured in the inactive digits."""
    def __init__(self,mode,radius):
        super().__init__(mode,radius)
        self.lag = 0.

    def observe(self,ms,spots):
        super().observe(ms,spots)
        if not self.visual.fault and spots and spots[0].capture==round(self.e*1000)+590:
            center = sum(self.visual.points[k][0] for k in ("middle","ring","little"))/3
            self.lag = max(0.,min(1.,7.-center))

    def prepare(self,t):
        a = super().prepare(t)
        u = t-self.e
        a[8] -= .010*self.lag*(ramp(u,.64,.04)-ramp(u,.74,.08))
        return a


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--faults",action="store_true")
    parser.add_argument("--count",type=int,default=2)
    parser.add_argument("--seed",type=int,default=20307000)
    parser.add_argument("--lead",action="store_true")
    parser.add_argument("--mounts",nargs="+",choices=list(RIGS))
    args = parser.parse_args()
    jobs = []
    for name,rig in RIGS.items():
        if args.mounts and name not in args.mounts:
            continue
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
                             "screen",FIXTURES[case],"40",True,rig,args.lead))
    with ProcessPoolExecutor(max_workers=6) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
