"""Fixed camera, colour identities and atomic capture batches. Seconds."""
from dataclasses import dataclass
import numpy as np

NAMES = ("index","middle","ring","little","thumb")


@dataclass(frozen=True)
class Spot:
    name: str
    capture: int
    u: float
    v: float


def detect(rgb,stamp):
    # Only one compact component of sufficient size per unique colour.
    r,g,b = rgb.astype(np.int16).transpose(2,0,1)
    masks = [(g>60)&(g>r+45)&(g>b+45), (r>60)&(r>g+45)&(r>b+45)&(abs(g-b)<30),
             (b>60)&(b>g+45)&(b>r+45), (r>g+45)&(b>g+45)&(abs(r-b)<40),
             (g>r+45)&(b>r+45)&(abs(g-b)<40)]
    spots = []
    for name,mask in zip(NAMES,masks):
        y,x = np.where(mask)
        if len(x)<12 or np.ptp(x)>17 or np.ptp(y)>17:
            continue
        spots.append(Spot(name,stamp,float(x.mean()-159.5),float(y.mean()-79.5)))
    return tuple(spots)


class Tracker:
    def __init__(self):
        self.last = None
        self.stamp = None
        self.fault = None
        self.points = {}

    def accept(self,received,spots):
        if self.fault:
            return
        if len(spots)!=5 or {s.name for s in spots}!=set(NAMES):
            self.fault = "identity"
            return
        ts = spots[0].capture
        if any(s.capture!=ts for s in spots):
            self.fault = "mixed"
        elif self.stamp is not None and ts<=self.stamp:
            self.fault = "order"
        elif not 0<=received-ts<=80:
            self.fault = "age"
        for i,s in enumerate(spots):
            if not np.isfinite([s.u,s.v]).all():
                self.fault = "invalid"
            if any((s.u-a.u)**2+(s.v-a.v)**2<9**2 for a in spots[:i]):
                self.fault = "overlap"
        if not self.fault:
            self.points = {s.name:(s.u,s.v) for s in spots}
            self.last,self.stamp = received,ts

    def tick(self,ms):
        if self.last is None and ms>80 or self.last is not None and ms-self.last>30:
            self.fault = self.fault or "stale"
