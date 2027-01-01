"""Optional current waveforms using the existing semantic gate."""
from .semantic_control import SemanticPolicy
from .reduced18_visual_policy import ramp


class Brake(SemanticPolicy):
    def __init__(self,mode,radius,calibrations,profile):
        super().__init__(mode,radius,calibrations)
        self.profile = profile

    def command(self,ms):
        a = super().command(ms)
        if self.profile=="original":
            return a
        t = ms*.001
        if self.abort is not None:
            if self.profile=="thumb14" and not .41<=self.abort<.55:
                return a
            if self.abort<1.5:
                width = .014
                if self.profile in ("split","soft") and self.abort>1.:
                    width = .040
                return self.last+(self.retract-self.last)*ramp(t,self.abort,width)
            return a
        if self.profile in ("gentle","soft"):
            # Spread rising current over a longer interval. Do not advance
            # permission, alter support, or move the release/beat clocks.
            for c in self.task[:2]:
                if c.midi not in self.ready:
                    continue
                v = t-c.on
                if c.midi==60:
                    start,width = (.145,.126) if self.profile=="gentle" else (.137,.102)
                    delta = ramp(v,-start,width)-ramp(v,-.131,.09)
                    a[9] += .362*delta
                    a[10] += .785*delta
                elif c.midi==62:
                    start,width = (.145,.144) if self.profile=="gentle" else (.138,.122)
                    a[0] += .526*(ramp(v,-start,width)-ramp(v,-.132,.11))
        return a
