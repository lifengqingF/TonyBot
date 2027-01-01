"""Opt-in 800 ms approach screen. Only scheduled cues and packet evidence."""
from .semantic_control import SemanticEight
from .reduced18_visual_policy import ramp


class Guard(SemanticEight):
    def __init__(self,*args):
        super().__init__(*args)
        self.confirmed = set()
        self.lag = False


    def observe_packet(self,p):
        points = super().observe_packet(p)
        if not self.visual.fault and p.receipt_ms<.3*1000:
            self.lag = p.receipt_ms-p.views[0].capture_ms>=30
        if self.visual.fault:
            return points
        for c in self.task:
            remaining = round(c.on*1000)-p.receipt_ms
            if 100<=remaining<=135 and c.name in points:
                f = next(f for f in p.views[0].features if f.label==c.name)
                if f.status=="visible" and abs(f.center_px[0]-c.column)<8 and c.midi in self.ready:
                    self.confirmed.add(c.midi)
        return points

    def prepare(self,t):
        a = super().prepare(t)
        v = t-self.e
        if self.lag:
            a[8] -= .024*(ramp(v,.39,.10)-ramp(v,.61,.11))
            a[3] += .014*(ramp(v,.29,.13)-ramp(v,.64,.11))
            a[1] += .019*(ramp(v,1.16,.12)-ramp(v,1.42,.11))
        u = t-self.e-3*.8
        # Open the inactive little finger during A4 release. Return before B4.
        a[7] += .012*(ramp(u,.12,.10)-ramp(u,.57,.10))
        return a

    def command(self,ms):
        for c in self.task:
            if ms==round(c.on*1000)-99 and c.midi not in self.confirmed:
                self.visual.fault = self.visual.fault or "late_gate"
        a = super().command(ms)
        t = ms*.001
        if self.abort is None and 60 in self.ready:
            # Delay C4 flexion and support rise 8 ms, keep release fixed.
            v = t-.55
            delta = ramp(v,-.123,.09)-ramp(v,-.131,.09)
            a[9] += .362*delta
            a[10] += .785*delta
            support = ramp(v,-.075,.067)-ramp(v,-.083,.067)
            a[12] -= .45*support
            a[14] -= .32*support
            a[16] -= .15*support
        elif self.abort is not None and .41<=self.abort<.55:
            a = self.last+(self.retract-self.last)*ramp(t,self.abort,.012)
        if self.abort is not None:
            cue = min(self.task,key=lambda c:abs(c.on-self.abort))
            age = self.abort-cue.on
            if .072<=age<.15:
                flex = {"index":[0],"middle":[2],"ring":[4],"little":[6],"thumb":[9,10]}
                for ids,start,width in [(flex[cue.name],.06,.075 if cue.name=="thumb" else .08),
                                        ([12,14,16],.072 if cue.name=="thumb" else .070,
                                         .063 if cue.name=="thumb" else .065)]:
                    fraction = (1-ramp(t-cue.on,start,width))/max(1e-9,1-ramp(age-.001,start,width))
                    a[ids] = self.retract[ids]+(self.last[ids]-self.retract[ids])*fraction
            if cue.name!="thumb" and -.08<=age<.15:
                a[10] -= .035*ramp(t,self.abort,.085)
        return a
