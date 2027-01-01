"""Grouped policy. Only task, clock and delayed camera pixels enter this module."""
from dataclasses import dataclass
import numpy as np
from .reduced18_visual_policy import ramp

# Physical ownership, fixed wiring. Unmounted groups never receive commands.
GROUPS = {"index":(1,2),"middle":(3,4),"ring":(5,6),"little":(7,8),
          "thumb":(9,10,11),"shoulder":(12,13,14),"elbow":(15,),
          "forearm":(16,),"wrist":(17,18)}
HAND = ("index","middle","ring","little")
KEYS = (60,62,64,65)
# Fixed camera calibration at the working plane, pixels relative to centre.
COLUMNS = (-85.68,-28.56,28.56,85.68)


@dataclass(frozen=True)
class Strike:
    finger: str
    midi: int
    onset: float


def plan(beats, interval=.35):
    """Task layer. Resolve fixed-key assignments and enforce two concurrent slots."""
    result = []
    if interval<.3 or not np.isfinite(interval):
        raise ValueError("overlapping strike windows")
    for n,keys in enumerate(beats):
        if not 1<=len(keys)<=2 or len(set(keys))!=len(keys):
            raise ValueError("one or two distinct keys per beat")
        for midi in keys:
            result.append(Strike(HAND[KEYS.index(midi)],midi,round(.36+n*interval,4)))
    if not result:
        raise ValueError("empty task")
    return tuple(result)


def positions(image):
    r,g,b = image.astype(float).transpose(2,0,1)
    masks = [(g>50)&(g>r+35)&(g>b+35), (r>50)&(r>g+35)&(r>b+35),
             (b>50)&(b>g+35)&(b>r+35), (r>g+35)&(b>g+35)]
    out = {}
    for name,mask in zip(HAND,masks):
        y,x = np.where(mask)
        if len(x)>=12:
            out[name] = float(x.mean()-(image.shape[1]-1)/2)
    return out


class Hand:
    """Visual coordination at frame rate with latched faults and strike permissions."""
    def __init__(self, task):
        self.task = task
        self.origin = None
        self.last = None
        self.fault = None
        self.allowed = set()
        self.errors = {}

    def observe(self,t,rgb):
        x = positions(rgb)
        if len(x)!=4:
            self.fault = "lost_marker"
            return
        if any(x[b]-x[a]<29 for a,b in zip(HAND,HAND[1:])):
            self.fault = "spacing"
            return
        self.errors = {name:x[name]-col for name,col in zip(HAND,COLUMNS)}
        if self.origin is None:
            self.origin = self.errors.copy()
        self.last = t
        for strike in self.task:
            if .13 <= strike.onset-t <= .16 and abs(self.errors[strike.finger])<14:
                self.allowed.add(strike)

    def intents(self,t):
        if self.last is not None and t-self.last>.041:
            self.fault = "stale_camera"
        if self.fault or self.origin is None:
            return {}
        active = {s.finger:t-s.onset for s in self.task if s in self.allowed
                  and -.13<=t-s.onset<.135}
        return {name:(self.origin[name],self.errors[name],active.get(name)) for name in HAND}


def finger(t,initial,error,phase):
    """Local flex/spread coordination. Timed flex and visually corrected spread."""
    side = -.00225*initial*ramp(t,.03,.14)-.00045*error
    pulse = 0 if phase is None else ramp(phase,-.13,.1)-ramp(phase,.055,.08)
    return -.05+.39*pulse,side


def currents(t,intents):
    """Motor layer. M1–8 only. Invalid groups fail closed."""
    amps = np.zeros(8)
    if set(intents)!=set(HAND):
        return amps
    for name,values in intents.items():
        amps[np.array(GROUPS[name])-1] = finger(t,*values)
    if not np.isfinite(amps).all():
        raise ValueError("invalid current")
    return np.clip(amps,-.75,.75)
