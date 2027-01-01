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

    def observe(self,ms,spots):
        previous = self.bias[65]
        super().observe(ms,spots)
        if self.beat==1.2:
            # The pad is still moving rapidly during the early frames.
            dt = self.e+self.beat-ms*.001
            self.bias[65] = previous if dt>.34 else previous+.5*(self.bias[65]-previous)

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
        if self.beat<=1.5:
            # Drive yaw earlier than thumb opposition. Let the wrist settle
            # before image-based alignment, with no change to the event clock.
            yaw1 = ramp(t,self.e+.17,.46)
            yaw2 = ramp(t,self.e+self.beat+.17,.40)
            if self.beat==1.2:
                yaw1 = ramp(t,self.e+.15,.28)
                yaw2 = ramp(t,self.e+self.beat+.13,.29)
            a[11] = -10.7*(.028*yaw1+.037*yaw2)
            a[11] -= .045*(ramp(t,self.e+.17,.23)-ramp(t,self.e+.60,.27))
            a[11] -= .036*(ramp(t,self.e+self.beat+.21,.33)-ramp(t,self.e+self.beat+.85,.29))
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
        if self.beat==1.5:
            g = self.e+2*self.beat
            a[1] -= .022*(ramp(t,g-.29,.16)-ramp(t,g+.15,.24))
        return a

    def command(self,ms):
        self.visual.tick(ms)
        if not self.visual.fault:
            a = super().command(ms)
            # Advance only the rising motor profiles. The task, visual
            # permission, initial lead and release clocks do not move.
            if self.beat<2:
                for cue in self.task:
                    if cue.midi not in self.ready or cue.midi not in (69,72):
                        continue
                    u = ms*.001-cue.on
                    early = (.005 if self.beat<=1.5 else .010) if cue.midi==72 else .004
                    delta = ramp(u+early,-.126,.11)-ramp(u,-.126,.11)
                    a[6 if cue.midi==72 else 2] += (.60-.074)*delta
                    support = ramp(u+early,-.051,.055)-ramp(u,-.051,.055)
                    a[[12,14,16]] += np.array([-.45,-.32,-.15])*support
                    if cue.midi==72:
                        a[6] -= .018*(ramp(u+early,-.12,.08)-ramp(u+early,-.018,.038))
            return a
        t = ms*.001
        if self.abort is None:
            self.abort = t
            # Freeze positioning and preserve already lifted inactive digits.
            self.retract = self.prepare(t)
            self.retract[:8:2] = np.minimum(self.last[:8:2],self.retract[:8:2])
            self.retract[10] = min(self.last[10],self.retract[10])
            self.retract[1:8:2] = self.last[1:8:2]
            self.retract[[8,11,17]] = self.last[[8,11,17]]
        out = self.last+(self.retract-self.last)*ramp(t,self.abort,.075)
        # If F4 is already in its release phase, complete its decreasing
        # command envelope. Never start a new strike or restore load.
        f = next(c.on for c in self.task if c.midi==65)
        age = self.abort-f
        if 65 in self.ready and .06<=age<.19:
            for ids,begin,width in [([9,10],.06,.075),([12,14,16],.072,.063)]:
                weight = (1-ramp(t-f,begin,width))/max(1e-9,1-ramp(age-.001,begin,width))
                rest = self.retract[ids]
                out[ids] = rest+(self.last[ids]-rest)*weight
        return out
