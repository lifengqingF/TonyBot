"""Optional, removable commissioning head. No repertoire interface."""
import numpy as np
from .key_patch import Corridor
from .dynamic_aperture import beam_hits

SOURCE = (-24,-90,235)
TARGETS = ((-17,5,40),(100,-21,35))
BUNDLE = np.array([[0,0,0],[.5,0,0],[-.5,0,0],[0,.5,0],[0,-.5,0]])
DIRECTIONS = np.asarray(TARGETS)[:,None,:]+BUNDLE-SOURCE
NOMINAL = np.linalg.norm(DIRECTIONS,axis=2)


class Head:
    def __init__(self,m,groups,seed):
        self.m,self.groups = m,groups
        self.rng = np.random.default_rng(seed+852)
        self.audit = []

    def capture(self,d,ms):
        # IDs are evaluator-only. No perfect target identification.
        frame = []
        for target in TARGETS:
            ids,distances = beam_hits(self.m,d,self.groups,SOURCE,target)
            self.audit.append([ms,[self.m.geom(g).name if g>=0 else None for g in ids]])
            frame.append((np.rint(20*(1000*distances+self.rng.normal(0,.05,5)))/20).tolist())
        return ms,frame


def reading(frame):
    if frame is None:
        return None
    ranges = np.asarray(frame)
    if ranges.shape!=(2,5) or not np.isfinite(ranges).all():
        return None
    apparent = (ranges-NOMINAL)*(-DIRECTIONS[:,:,2]/NOMINAL)
    if np.ptp(apparent,axis=1).max()>.5 or abs(apparent[1].mean())>.45:
        return None
    z = float(apparent[0].mean()-apparent[1].mean())
    return z if -1<=z<=12 else None


class Controller(Corridor):
    def deliver(self,ms):
        while self.pending and self.pending[0][0]<=ms:
            due,(s,frame),command = self.pending.pop(0)
            value = reading(frame)
            valid = due==ms and ms-s==8 and (self.last is None or s==self.last+4) and value is not None
            self.rows.append([s,ms,command,value,valid,frame])
            if not valid:
                self.trip = self.trip or ms
            self.last = s
        if 6500<=ms<=7800 and (self.last is None or ms-self.last>12):
            self.trip = self.trip or ms
        if ms==6620 and (len(self.rows)<70 or abs(np.median([r[3] for r in self.rows[-20:] if r[4]] or [10]))>.35):
            self.trip = self.trip or ms
