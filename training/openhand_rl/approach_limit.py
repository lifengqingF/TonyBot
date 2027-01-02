"""M1-only driver governor. No load inference or output to the score policy."""
import numpy as np
from .reduced18_visual_policy import ramp

PROFILES = {"coastA","coastB"}


class Governor:
    def __init__(self):
        self.cut = 0.
        self.trace = []
        self.stale = False

    def limit(self,ms,packets,target):
        # Last six local 1 kHz packets available with 3 ms transport.
        batch = [p for p in packets[-9:] if p[1]<=ms][-6:]
        valid = len(batch)==6 and all(ok and t==ms-8+j and receipt==t+3
                   and 0<t*1000+437.5-stamp<160 and 0<=code<16384
                   and int(code)==code and abs(amps)<=.675
                   for j,(t,receipt,stamp,code,amps,_,ok) in enumerate(batch))
        self.stale |= not valid
        if self.stale:
            return min(target,0.)
        speed = ((batch[-1][3]-batch[0][3]+8192)%16384-8192)*2*np.pi/16384*4.4/.005
        iq = batch[-1][4]
        # Emphasize forward speed before peak winding. Remove the trim
        # on deceleration to avoid driving the unwinding transient.
        window = ramp(ms,6650,15)-ramp(ms,6740,12)
        ceiling = 80+50*ramp(ms,6680,43)
        goal = min(.045,.0025*max(0.,speed-ceiling))*window if iq>.10 else 0.
        self.cut = float(np.clip(goal,self.cut-.004,self.cut+.004))
        cut = min(self.cut,max(0.,target))
        self.trace.append([ms,speed,iq,ceiling,cut])
        return target-cut
