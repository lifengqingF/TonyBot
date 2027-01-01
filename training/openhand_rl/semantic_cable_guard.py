"""Bounded motor corrections based only on time and observed index elevation."""
from .semantic_brake_control import Brake
from .reduced18_visual_policy import ramp


class CableGuard(Brake):
    def __init__(self,mode,radius,calibrations):
        super().__init__(mode,radius,calibrations,"thumb14")
        self.lift = 0.
        self.attack = (.092,.086)
        self.unload = (.032,-.030,-.060,-.040,.240,.135,.025)

    def observe_packet(self,packet):
        points = super().observe_packet(packet)
        if not self.visual.fault and "index" in points:
            v = packet.views[0]
            if round(self.e*1000)+180<=v.capture_ms<=round(self.e*1000)+260:
                index = v.features[0]
                if index.status=="visible":
                    self.lift = max(self.lift,min(1.,(index.center_px[1]+24.)/1.6))
        return points

    def prepare(self,t):
        a = super().prepare(t)
        u = t-self.e
        a[0] -= .067*self.lift*(ramp(u,.21,.10)-ramp(u,.58,.17))
        if 65 in self.ready:
            f = u-self.beat
            delta = ramp(f,-self.attack[0],self.attack[1])-ramp(f,-.113,.09)
            a[9] += .362*delta
            a[10] += .785*delta
            support = ramp(f,-.053,.067)-ramp(f,-.065,.067)
            a[12] -= .45*support
            a[14] -= .32*support
            a[16] -= .15*support
        return a

    def command(self,ms):
        a = super().command(ms)
        t = ms*.001
        if self.abort is not None:
            if .41<=self.abort<.55:
                a[10] -= .035*ramp(t,self.abort+.022,.073)
            if -.095<=self.abort-self.e-self.beat<0:
                width,op,middle,index,lower,flex,raise_mid = self.unload
                a = self.last+(self.retract-self.last)*ramp(t,self.abort,width)
                a[10] += lower*ramp(t,self.abort,.055)
                a[9] += flex*ramp(t,self.abort,.050)
                a[2] -= raise_mid*ramp(t,self.abort,.046)
                a[8] += op*ramp(t,self.abort,.044)
                a[3] += middle*ramp(t,self.abort,.045)
                a[1] += index*ramp(t,self.abort,.045)
        return a
