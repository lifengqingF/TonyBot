"""Fixed-clock scale curriculum. RGB observations inherited from the octave."""
from dataclasses import replace
import numpy as np
from .reduced18_octave_policy import Octave, plan as baseline
from .reduced18_visual_policy import ramp


def schedule(mode,beat):
    if mode not in ("scale","cross") or beat not in (2000,1800,1500,1200):
        raise ValueError("unsupported curriculum stage")
    return tuple(replace(c,on=(550+j*beat)/1000) for j,c in enumerate(baseline(mode)))


class Tempo(Octave):
    def __init__(self,mode,beat):
        super().__init__(mode)
        self.task = schedule(mode,beat)
        self.e = next(c.on for c in self.task if c.midi==64)
        self.first = self.e+.30
        self.beat = beat/1000
        self.retract = None

    def prepare(self,t):
        a = np.zeros(18)
        a[:8:2] = -.05
        a[9:11] = [-.012,-.145]
        # Compress positioning time only. Preserve fixed local strike/release windows.
        ratio = self.beat/2.
        first = self.first
        step = ramp(t,first,.88*ratio)
        second = ramp(t,first+self.beat+.01,.88*ratio)
        shift = .028*step+.037*second
        a[11],a[17] = -10.7*shift,8.*shift
        a[16] = .06*(step-ramp(t,first+.84*ratio,.29*ratio))
        a[:8:2] -= .034*(step-second)
        a[8] = -.198*(step-second)
        a[10] -= .035*second
        a[1:8:2] = np.array([.034,.028,.014,0.])*second
        if self.task[-1].midi>=69:
            fan = ramp(t,first+2*self.beat+.03,.75*ratio)
            a[1:8:2] += np.array([0.,.014,.030,.045])*fan
        for c in self.task:
            channel = 8 if c.name=="thumb" else ("index","middle","ring","little").index(c.name)*2+1
            a[channel] += self.bias[c.midi]*(1-ramp(t,c.on+.32,.4))
        a[1] = min(.055,a[1])
        return a

    def command(self,ms):
        self.visual.tick(ms)
        if not self.visual.fault:
            return super().command(ms)
        t = ms*.001
        if self.abort is None:
            self.abort = t
            # Freeze positioning and preserve already lifted inactive digits.
            self.retract = self.prepare(t)
            self.retract[:8:2] = np.minimum(self.last[:8:2],self.retract[:8:2])
            self.retract[10] = min(self.last[10],self.retract[10])
            self.retract[1:8:2] = self.last[1:8:2]
            self.retract[[8,11,17]] = self.last[[8,11,17]]
        return self.last+(self.retract-self.last)*ramp(t,self.abort,.075)
