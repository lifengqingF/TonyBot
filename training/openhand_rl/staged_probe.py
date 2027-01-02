"""Isolated calibration only. Never part of timed musical control."""
import numpy as np
from .optical_probe import Controller
from .reduced18_visual_policy import ramp


class TwoLoads(Controller):
    def deliver(self,ms):
        count = len(self.rows)
        super().deliver(ms)
        if self.trip is not None or len(self.rows)==count or len(self.rows)<5:
            return
        # Last 16 ms optical displacement. Trip early in an unexpected stroke.
        z = self.rows[-1][3]
        velocity = (z-self.rows[-5][3])/16.
        if z>2.5 or z+32*max(0.,velocity)>3.5:
            self.trip = ms

    def current(self,ms,authorized):
        if not authorized:
            return -.05
        target = -.05+.415*ramp(ms,6630,390)+.025*ramp(ms,7070,100)-.44*ramp(ms,7240,300)
        if self.trip is not None:
            target = -.05
        self.amps += float(np.clip(target-self.amps,-.005,.002))
        return self.amps
