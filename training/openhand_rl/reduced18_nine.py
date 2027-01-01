"""Separate 900 ms development trial. Local attack times stay in real seconds."""
from dataclasses import replace
from .reduced18_tempo_policy import Tempo
from .reduced18_visual_policy import ramp


class Nine(Tempo):
    def __init__(self,mode,radius):
        super().__init__(mode,1200)
        self.task = tuple(replace(c,on=(550+i*900)/1000) for i,c in enumerate(self.task))
        self.e = next(c.on for c in self.task if c.midi==64)
        self.first = self.e+.27
        self.beat = .9
        self.ratio = 25/radius

    def observe(self,ms,spots):
        previous = self.bias[65]
        super().observe(ms,spots)
        if not self.visual.fault and spots:
            dt = self.e+self.beat-spots[0].capture*.001
            self.bias[65] = previous if dt>.34 else previous+.5*(self.bias[65]-previous)

    def prepare(self,t):
        a = super().prepare(t)
        u = t-self.e
        f,g = u-self.beat,u-2*self.beat
        a[11] = self.ratio*(-10.7*(.028*ramp(u,.14,.21)+.037*ramp(f,.14,.21))
                            -.14*(ramp(f,.15,.15)-ramp(f,.50,.23)))
        a[0] -= .046*(ramp(u,.15,.18)-ramp(u,.58,.17))
        a[0] -= .021*(ramp(f,.33,.12)-ramp(f,.57,.12))
        a[8] += .010*(ramp(f,-.17,.12)-ramp(f,.17,.10))
        a[3] -= .014*(ramp(f,.06,.12)-ramp(f,.27,.13))
        a[1] += .012*(ramp(g,-.40,.12)-ramp(g,-.16,.10))
        a[1] -= .019*(ramp(g,-.16,.12)-ramp(g,.17,.15))
        a[5] += .006*(ramp(g,.38,.16)-ramp(g,.70,.15))
        a[7] += .007*(ramp(g,1.24,.17)-ramp(g,1.60,.16))
        if 65 in self.ready:
            delta = ramp(f,-.113,.09)-ramp(f,-.117,.09)
            a[9] += .362*delta
            a[10] += .785*delta
            support = ramp(f,-.065,.067)-ramp(f,-.069,.067)
            a[12] -= .45*support
            a[14] -= .32*support
            a[16] -= .15*support
        if 67 in self.ready:
            a[0] += .526*(ramp(g,-.128,.11)-ramp(g,-.132,.11))
            support = ramp(g,-.053,.055)-ramp(g,-.057,.055)
            a[12] -= .45*support
            a[14] -= .32*support
            a[16] -= .15*support
        if self.task[-1].midi==72 and 72 in self.ready:
            v = t-self.task[-1].on
            a[6] -= .018*(ramp(v,-.12,.04)-ramp(v,-.08,.04))
            a[6] += .016*(ramp(v,-.055,.03)-ramp(v,-.012,.035))
        return a
