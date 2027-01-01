"""H: fixed-beat octave planner. Only time and captured marker positions enter control."""
from dataclasses import dataclass
import numpy as np
from .reduced18_sight import Tracker
from .reduced18_visual_policy import ramp

NOTES = (60,62,64,65,67,69,71,72)
DIGIT = ("thumb","index","middle","thumb","index","middle","ring","little")
FLEX = {"index":0,"middle":2,"ring":4,"little":6}
COLUMNS = (-83.,-55.6,-28.9,-1.7,25.4,52.,79.,106.)
SEGMENTS = {"start":(0,1),"finish":(5,6,7),"cross":(2,3,4),"scale":tuple(range(8))}


@dataclass(frozen=True)
class Cue:
    midi: int
    name: str
    on: float
    column: float


def plan(mode):
    if mode in SEGMENTS:
        ids = SEGMENTS[mode]
    else:
        ids = (NOTES.index(int(mode)),)
    first = 2.55 if ids[0]>=3 else .55
    return tuple(Cue(NOTES[i],DIGIT[i],first+2*j,COLUMNS[i]) for j,i in enumerate(ids))


class Octave:
    def __init__(self,mode):
        self.task = plan(mode)
        self.visual = Tracker()
        self.ready = set()
        self.bias = {c.midi:0. for c in self.task}
        self.abort = None
        self.last = np.zeros(18)
        self.e = next((c.on for c in self.task if c.midi==64),None)
        self.first = self.e+.30 if self.e is not None else .12

    def observe(self,ms,spots):
        self.visual.accept(ms,spots)
        if self.visual.fault:
            return
        for c in self.task:
            dt = c.on-ms*.001
            if .10<=dt<=.49:
                error = self.visual.points[c.name][0]-c.column
                gain = .0005 if c.name=="thumb" else -.0012
                self.bias[c.midi] = float(np.clip(self.bias[c.midi]+gain*error,-.05,.05))
                if .14<=dt<=.21 and abs(error)<8:
                    self.ready.add(c.midi)

    def prepare(self,t):
        a = np.zeros(18)
        a[:8:2] = -.05
        a[9:11] = [-.012,-.145]
        first = self.first
        step = ramp(t,first,.88) if self.task[-1].midi>=65 else 0.
        second = ramp(t,first+2.01,.88) if self.e is not None and self.task[-1].midi>=67 else (
            step if self.task[0].midi>=67 else 0.)
        shift = .028*step+.037*second
        a[11],a[17] = -10.7*shift,8.*shift
        a[16] = .06*(step-ramp(t,first+.84,.29)) if step else 0.
        a[:8:2] -= .034*(step-second)
        a[8] = -.198*(step-second)
        a[10] -= .035*second
        a[1:8:2] = np.array([.034,.028,.014,0.])*second
        if self.task[-1].midi>=69:
            fan = ramp(t,first+4.03,.75) if self.e is not None else second
            a[1:8:2] += np.array([0.,.014,.030,.045])*fan
        for c in self.task:
            channel = 8 if c.name=="thumb" else FLEX[c.name]+1
            a[channel] += self.bias[c.midi]*(1-ramp(t,c.on+.32,.4))
        a[1] = min(.055,a[1])
        return a

    def command(self,ms):
        t = ms*.001
        self.visual.tick(ms)
        if self.visual.fault:
            if self.abort is None:
                self.abort = t
            lift = self.last.copy()
            lift[:8:2] = -.05
            lift[9:11] = [-.012,-.145]
            lift[[12,14,16]] = 0.
            return self.last+(lift-self.last)*ramp(t,self.abort,.045)
        if hasattr(self,"attack_clock"):
            t = self.attack_clock(t)
        a = self.prepare(t)
        for c in self.task:
            if c.midi not in self.ready:
                continue
            u = t-c.on
            if c.name=="thumb":
                advance = .014 if c.midi==60 else 0.
                pulse = ramp(u,-.117-advance,.09)-ramp(u,.06,.075)
                a[9] += .362*pulse
                a[10] += .785*pulse-.012*(ramp(u,.1,.05)-ramp(u,.19,.10))
                support = ramp(u,-.069-advance,.067)-ramp(u,.072,.063)
            else:
                start = .126 if c.midi>=69 else .132
                pulse = ramp(u,-start,.11)
                lead = ramp(u,-.19,.09)
                a[FLEX[c.name]] += .074*(lead-pulse)+.60*(pulse-ramp(u,.06,.08))
                extra = .01 if c.midi>=67 else .045
                a[10] -= extra*(ramp(u,.115,.05)-ramp(u,.43,.15))
                support = ramp(u,-start+.075,.055)-ramp(u,.07,.065)
            a[[12,14,16]] += np.array([-.45,-.32,-.15])*support
        self.last = np.clip(a,-.75,.75)
        return self.last
