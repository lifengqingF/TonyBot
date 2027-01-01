"""Local spread corrections on the surveyed lead profile."""
from .reduced18_install import Lead
from .reduced18_visual_policy import ramp


class Spacing(Lead):
    def prepare(self,t):
        a = super().prepare(t)
        f = t-self.e-.9
        g = f-.9
        # Give the retracting thumb room, then clear the middle during G4.
        a[3] -= .018*(ramp(f,.015,.110)-ramp(f,.24,.12))
        a[3] += .003*(ramp(g,-.45,.10)-ramp(g,-.25,.09))
        a[5] += .011*(ramp(g,-.36,.13)-ramp(g,-.06,.14))
        return a

    def command(self,ms):
        out = super().command(ms)
        if self.abort is not None and -.16<=self.abort-self.e-.9<-.05:
            opening = ramp(ms*.001,self.abort,.075)
            out[3] -= .032*opening
            out[1] -= .032*opening
        return out
