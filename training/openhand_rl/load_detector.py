"""Passive observer of delayed packets, never an actuation permission."""
from collections import deque
import numpy as np


class Observer:
    def __init__(self):
        self.history = deque(maxlen=12)
        self.rest = []
        self.tripped = False
        self.last = 6399
        self.counts = [0,0]
        self.detected = [None,None]

    def receive(self,now,row):
        t,receipt,z,code,iq,requested,stamp,ok = row
        if (self.tripped or t!=self.last+1 or receipt!=now or receipt-t!=3 or not ok
                or not np.isfinite(row).all() or not 0<=code<16384 or int(code)!=code
                or not 0<t*1000+437.5-stamp<160 or abs(iq)>.675 or abs(z)>3.2):
            self.tripped = True
            return
        self.last = t
        if t<6600:
            self.rest.append(z)
        self.history.append(row)
        if t<6660 or t>6800:
            return
        past = list(self.history)
        def velocity(end):
            return ((past[end][3]-past[end-3][3]+8192)%16384-8192)*(2*np.pi/16384)/.003
        speed = velocity(-1)
        braking = max(velocity(j) for j in range(-8,-1))-speed
        allowed = iq>.20 and requested>.20 and 8<speed<65
        for k,val in enumerate((braking>2.,z-np.median(self.rest)>.18)):
            self.counts[k] = self.counts[k]+1 if allowed and val else 0
            if self.counts[k]>=2 and self.detected[k] is None:
                self.detected[k] = now
