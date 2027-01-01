"""Experimental hand shaping with the existing visual readiness gate."""
from .reduced18_clearance import ClearancePolicy
from .reduced18_visual_policy import ramp


class SpreadPolicy(ClearancePolicy):
    def prepare(self,t):
        a = super().prepare(t)
        if self.beat==1.:
            u = t-self.e
            a[8] += .010*(ramp(u,.83,.12)-ramp(u,1.17,.10))
            a[1] -= .021*(ramp(u,1.74,.13)-ramp(u,2.17,.15))
            a[5] += .006*(ramp(u,2.42,.16)-ramp(u,2.78,.15))
        return a
