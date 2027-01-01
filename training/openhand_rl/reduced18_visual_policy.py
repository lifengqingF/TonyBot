"""Controller boundary: clock and delayed RGB in, two signed motor currents out."""
import numpy as np


def locate(rgb):
    # Track green paint on the pad. The fixed camera centres C4 at column 79.5.
    red, green, blue = rgb.astype(float).transpose(2,0,1)
    y,x = np.where((green>50) & (green>red+35) & (green>blue+35))
    if len(x)<12:
        return None
    return (float(x.mean()-79.5),float(y.mean()-59.5))


def ramp(t,start,width):
    s = min(1., max(0., (t-start)/width))
    return s*s*(3-2*s)


class VisualPolicy:
    def __init__(self, amplitude, start, release):
        self.amplitude,self.start,self.release = amplitude,start,release
        self.initial = None
        self.latest = None

    def observe(self, rgb):
        self.latest = locate(rgb)
        if self.initial is None:
            self.initial = self.latest

    def command(self,t):
        if self.latest is None:
            return np.zeros(2)
        x,y = self.latest
        side = -.00225*self.initial[0]*ramp(t,.03,.14) - .00045*x
        press = ramp(t,self.start,.1)-ramp(t,self.release,.08)
        flex = -.05 + (self.amplitude+.05)*press
        return np.clip([flex,side],-.75,.75)
