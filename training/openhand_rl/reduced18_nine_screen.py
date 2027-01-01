"""Paired mechanics and camera tests. Delivery jitter is in integer milliseconds."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from .reduced18_tolerance import CASES,EXTRA
from .reduced18_nine import Nine
from .reduced18_visual_policy import ramp

FIXTURES = CASES|EXTRA
DELAYS = ("20","40","jitter","startup","early","press","hold","release")
OFFSETS = dict(early=-150,press=-30,hold=90,release=160)


def latency(kind,seed,f4):
    rng = np.random.default_rng(seed+200000)
    if kind=="jitter":
        return lambda stamp: int(rng.integers(35,46))
    if kind=="startup":
        return lambda stamp: 60
    if kind in OFFSETS:
        return lambda stamp: 60 if stamp>=round(f4*1000)+OFFSETS[kind] else 40
    return lambda stamp: int(kind)


class Screen(Nine):
    def __init__(self,mode,radius):
        super().__init__(mode,radius)
        self.error = 0.
        self.early = 0.

    def command(self,ms):
        out = super().command(ms)
        if self.abort is not None and -.16<=self.abort-self.e-.9<-.05:
            # Open the middle finger away from the retracting thumb.
            opening = ramp(ms*.001,self.abort,.075)
            out[3] -= .082*opening
            out[1] -= .045*opening
        return out

    def prepare(self,t):
        a = super().prepare(t)
        u = t-self.e
        g = u-1.8
        a[8] -= .198*(ramp(u,.238,.396)-ramp(u,.27,.396))
        a[0] -= .008*(ramp(u,.2,.16)-ramp(u,.57,.17))
        a[11] -= .033*(ramp(u,.18,.12)-ramp(u,.45,.14))
        a[11] += .024*self.early*(ramp(u,.70,.08)-ramp(u,1.00,.12))
        a[11] += .010*self.error*ramp(g,-.34,.12)
        a[1] -= .005*self.error*(ramp(g,-.34,.11)-ramp(g,.14,.16))
        a[3] += (.011-.004*min(0.,self.error))*(ramp(g,-.34,.11)-ramp(g,-.08,.13))
        fan = .010*(ramp(g,-.39,.12)-ramp(g,-.16,.10))
        a[1] += fan
        a[3] += fan
        a[5] += .7*fan
        a[7] += .005*(ramp(g,1.24,.17)-ramp(g,1.78,.18))
        return a

    def observe(self,ms,spots):
        if spots and ms-spots[0].capture>45:
            self.visual.fault = self.visual.fault or "age"
            return
        super().observe(ms,spots)
        if not self.visual.fault and spots and spots[0].capture==round(self.e*1000)+650:
            center = sum(self.visual.points[k][0] for k in ("middle","ring","little"))/3
            self.early = max(0.,min(1.,center-11.8))
        if not self.visual.fault and spots and spots[0].capture==round(self.e*1000)+1410:
            center = sum(self.visual.points[k][0] for k in ("middle","ring","little"))/3
            self.error = max(-4.,min(4.,center-42.6))


if __name__=="__main__":
    from .reduced18_margin import run
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,default=1)
    parser.add_argument("--workers",type=int,default=6)
    parser.add_argument("--cases",nargs="+",choices=list(FIXTURES),default=["reference","stackLo","stackHi"])
    parser.add_argument("--delays",nargs="+",choices=DELAYS,default=["20","40"])
    parser.add_argument("--mode",choices=("scale","cross"),default="scale")
    parser.add_argument("--dual",action="store_true")
    args = parser.parse_args()
    jobs = []
    for delay in args.delays:
        for case in args.cases:
            folder = args.out/delay/case
            folder.mkdir(exist_ok=False,parents=True)
            for i in range(args.count):
                jobs.append((folder/f"{i:02}-{args.mode}.json",args.seed+i,args.mode,900,42,.675,
                             None,None,"screen",FIXTURES[case],delay,args.dual))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
