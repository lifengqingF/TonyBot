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
            if self.abort<1.5:
                return self.last+(self.retract-self.last)*ramp(t,self.abort,.014)
            return a
        if self.profile=="gentle":
            # Spread rising current over a longer interval. Do not advance
            # permission, alter support, or move the release/beat clocks.
            for c in self.task[:2]:
                if c.midi not in self.ready:
                    continue
                v = t-c.on
                if c.midi==60:
                    delta = ramp(v,-.145,.126)-ramp(v,-.131,.09)
                    a[9] += .362*delta
                    a[10] += .785*delta
                elif c.midi==62:
                    a[0] += .526*(ramp(v,-.145,.144)-ramp(v,-.132,.11))
        return a
