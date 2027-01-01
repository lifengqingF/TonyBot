"""Motor groups and event schedule. No plant import or evaluator input."""
import numpy as np
from .reduced18_visual_policy import ramp
from .reduced18_sight import Tracker

ORDER = ("middle","thumb","index")
TARGET = {"middle":-28.9,"thumb":-1.7,"index":25.4}
KEYS = {"middle":64,"thumb":65,"index":67}


def plan(mode):
    if mode=="home":
        return []
    if mode=="cross":
        return list(zip(ORDER,[.55,2.55,4.55]))
    return [(mode,.55 if mode=="middle" else 2.55)]


class Policy:
    def __init__(self,mode,params):
        self.mode,self.params = mode,params
        self.task = plan(mode)
        self.visual = Tracker()
        self.ready = set()
        self.bias = dict.fromkeys(ORDER,0.)
        self.abort = None
        self.last = np.zeros(18)

    def observe(self,ms,spots):
        self.visual.accept(ms,spots)
        if self.visual.fault:
            return
        t = ms*.001
        for name,on in self.task:
            dt = on-t
            if .10<=dt<=.49:
                error = self.visual.points[name][0]-TARGET[name]
                gain = .0005 if name=="thumb" else -.0012
                self.bias[name] = np.clip(self.bias[name]+gain*error,-.05,.05)
                if .14<=dt<=.21 and abs(error)<8:
                    self.ready.add(name)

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
        a = np.zeros(18)
        a[:8:2] = -.05
        a[9:11] = [-.012,-.145]
        # Shoulder yaw and counter-deviation, with a modest wrist pitch lift.
        first = .85 if self.mode=="cross" else .12
        step = ramp(t,first,.88) if self.mode in ("cross","thumb","index") else 0.
        second = ramp(t,2.86,.88) if self.mode=="cross" else (step if self.mode=="index" else 0.)
        shift = .028*step+.037*second
        a[11] = -10.7*shift
        a[17] = 8.*shift
        a[16] = .06*((step-ramp(t,first+.84,.29)) if step else 0.)
        a[:8:2] -= .034*(step-second)
        a[8] = -.187*(step-second)+self.bias["thumb"]
        a[1] = min(.055,.034*second+self.bias["index"])
        a[3] = self.bias["middle"]+.028*second
        a[5] = .014*second
        for name,on in self.task:
            if name not in self.ready:
                continue
            u = t-on
            if name=="thumb":
                pulse = ramp(u,-.117,.09)-ramp(u,.06,.075)
                a[9] += .362*pulse
                a[10] += .785*pulse-.012*(ramp(u,.1,.05)-ramp(u,.19,.10))
                support = ramp(u,-.069,.067)-ramp(u,.072,.063)
            else:
                amp,start,release = self.params
                lead = ramp(u,-.19,.09)
                pulse = ramp(u,-start,.11)
                a[2 if name=="middle" else 0] += .074*(lead-pulse)
                pulse -= ramp(u,release,.08)
                a[2 if name=="middle" else 0] += (amp+.05)*pulse
                if name=="index":
                    a[10] -= .045*ramp(u,.115,.05)
                else:
                    a[10] -= .045*(ramp(u,.115,.05)-ramp(u,.24,.08))
                support = ramp(u,-start+.075,.055)-ramp(u,release+.01,.065)

            a[[12,14,16]] += np.array([-.45,-.32,-.15])*support
        self.last = np.clip(a,-.75,.75)
        return self.last
