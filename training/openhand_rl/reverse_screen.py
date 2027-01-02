"""Offline isolated direction changes. No music or runtime probing."""
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from .reduced18_visual_policy import ramp


class Reversal:
    def __init__(self,seed,small=False):
        self.span = .118 if small else .15
        self.rng = np.random.default_rng(seed+310000)
        self.rows = []
        self.anchor = None
        self.stop = None
        self.amps = -.05

    def command(self,t,original,fault):
        if t<1250:
            return original
        if self.anchor is None:
            self.anchor = original.copy()
        if fault:
            self.stop = self.stop or t
        out = self.anchor.copy()
        demand = -.05 if self.stop else -.05+self.span*(ramp(t,1600,300)-ramp(t,2050,300)
                                                    +ramp(t,2500,300)-ramp(t,2950,300))
        self.amps += float(np.clip(demand-self.amps,-.001,.001))
        out[0] = self.amps
        return out

    def sample(self,i,foc,request):
        if i%2 or i<2600:
            return
        t = i*.5
        iq = round(float(foc.tracked[:,0].mean()+self.rng.normal(0,.002)),3)
        self.rows.append([t,t+3,round(foc.last_code*16384/(2*np.pi))%16384,iq,
                          float(request[0]),float(foc.last_stamp),foc.trip_us is None])


def execute(job):
    from .descent_screen import run
    case,variant,small = job
    return run(case,meter=variant,reversal="small" if small else True)


def cases(out,phase):
    for seed in {"dev":[20315800],"fresh":[20316100,20316101],"matched":[20316100,20316101],"check":[20316200,20316201]}[phase]:
        for delay in (("20",) if phase=="dev" else ("20","40")):
            for variant in ("normal","partial","loose","rough"):
                yield (out,"soft48_54",seed,"reference",delay,0,None,"impact"),variant,phase in ("matched","check")


if __name__=="__main__":
    out = Path(sys.argv[1])
    out.mkdir()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for result in pool.map(execute,cases(out,sys.argv[2])):
            print(result,flush=True)
