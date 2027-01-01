"""800 ms nominal motion study. No change to cue gates or local press lengths."""
from dataclasses import replace
from .reduced18_nine import Nine
from .reduced18_visual_policy import ramp


class Eight(Nine):
    def __init__(self,mode,radius):
        super().__init__(mode,radius)
        self.task = tuple(replace(c,on=(550+i*800)/1000) for i,c in enumerate(self.task))
        self.e = next(c.on for c in self.task if c.midi==64)
        self.beat = .8
        self.first = self.e+.21

    def observe(self,ms,spots):
        if spots and ms-spots[0].capture>45:
            self.visual.fault = self.visual.fault or "age"
            return
        super().observe(ms,spots)

    def prepare(self,t):
        a = super().prepare(t)
        u = t-self.e
        f,g = u-.8,u-1.6
        a[0] -= .002*(ramp(u,.17,.15)-ramp(u,.53,.16))
        a[11] -= .062*(ramp(u,.16,.13)-ramp(u,.39,.16))
        a[11] -= .069*(ramp(f,.16,.12)-ramp(f,.39,.15))
        a[3] += .023*(ramp(u,.35,.12)-ramp(u,.59,.12))
        a[3] += .014*(ramp(g,-.54,.11)-ramp(g,-.39,.15))
        a[3] -= .018*(ramp(f,.015,.11)-ramp(f,.24,.12))
        fan = .014*(ramp(g,-.39,.12)-ramp(g,-.16,.10))
        a[1] += fan+.011*(ramp(g,-.29,.08)-ramp(g,-.16,.1))
        a[3] += fan+.027*(ramp(g,-.39,.11)-ramp(g,-.08,.13))
        a[5] += fan+.020*(ramp(g,-.36,.13)-ramp(g,-.06,.14))
        a[7] += .014*(ramp(g,-.38,.12)-ramp(g,-.05,.16))
        a[7] += .009*(ramp(g,1.18,.17)-ramp(g,1.60,.18))
        for cue in self.task:
            if cue.midi not in self.ready or cue.midi not in (62,71,72):
                continue
            v = t-cue.on
            start = {62:.132,71:.126,72:.131}[cue.midi]
            advance = .0025 if cue.midi==62 else .004
            channel = {62:0,71:4,72:6}[cue.midi]
            a[channel] += .526*(ramp(v+advance,-start,.11)-ramp(v,-start,.11))
            support = ramp(v+advance,.075-start,.055)-ramp(v,.075-start,.055)
            a[12] -= .45*support
            a[14] -= .32*support
            a[16] -= .15*support
        return a
