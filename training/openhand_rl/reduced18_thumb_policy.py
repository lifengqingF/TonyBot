"""Motor-only thumb. A fixed-camera task with tracked green paint."""
import numpy as np
from .reduced18_visual_policy import ramp


def marker(rgb,channel):
    planes = rgb.astype(float).transpose(2,0,1)
    mask = planes[channel]>55
    for j in range(3):
        if j!=channel:
            mask &= planes[channel]>planes[j]+40
    y,x = np.where(mask)
    if len(x)<10:
        return None
    return float(x.mean()-(rgb.shape[1]-1)/2),float(y.mean()-(rgb.shape[0]-1)/2)


class Thumb:
    def __init__(self, policy):
        self.flex,self.abd,self.start,self.release = policy
        self.last = self.origin = None
        self.abort = None
        self.ready = False
        self.op = 0.
        self.error = None

    def observe(self,t,rgb):
        if self.abort:
            return
        loc = marker(rgb,1)
        if loc is None:
            self.abort = "lost_marker"
            return
        self.last = t
        self.error = loc[0]
        if self.origin is None:
            self.origin = self.error
            self.began = t
        if self.start-.05<=t<=self.start and abs(self.error)<14:
            self.ready = True

    def command(self,t):
        if self.last is None and t>.08 or self.last is not None and t-self.last>.030001:
            self.abort = self.abort or "stale"
        pulse = 0.
        if self.last is not None and not self.abort:
            self.op = .00185*self.origin*ramp(t,self.began,.105)+.00026*self.error
            if self.ready:
                pulse = ramp(t,self.start,.09)-ramp(t,self.release,.075)
        clear = .085*(ramp(t,self.release+.025,.05)-ramp(t,self.release+.135,.10)) if self.ready and not self.abort else 0.
        return np.clip([self.op,-.012+(self.flex+.012)*pulse,
                        -.145+(self.abd+.145)*pulse-clear],-.75,.75)
