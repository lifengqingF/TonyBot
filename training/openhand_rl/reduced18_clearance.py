"""Current-only local gestures for the fast octave."""
from .reduced18_margin_model import SectorPolicy
from .reduced18_visual_policy import ramp


class ClearancePolicy(SectorPolicy):
    def prepare(self,t):
        a = super().prepare(t)
        if self.beat==1.:
            u = t-self.e
            # Raise the inactive index during thumb passage.
            a[0] -= .026*(ramp(u,.15,.20)-ramp(u,.64,.19))
            a[0] -= .012*(ramp(u,1.37,.13)-ramp(u,1.64,.13))
            # Delay the thumb attack by 4 ms. Preserve release and task clocks.
            if 65 in self.ready:
                f = u-1.
                delta = ramp(f,-.113,.09)-ramp(f,-.117,.09)
                a[9] += .362*delta
                a[10] += .785*delta
                support = ramp(f,-.065,.067)-ramp(f,-.069,.067)
                a[12] -= .45*support
                a[14] -= .32*support
                a[16] -= .15*support
            if self.task[-1].midi==72 and 72 in self.ready:
                # Reduce impact speed and maintain little-finger load near key-on.
                v = t-self.task[-1].on
                a[6] -= .018*(ramp(v,-.12,.04)-ramp(v,-.08,.04))
                a[6] += .016*(ramp(v,-.055,.03)-ramp(v,-.012,.035))
        return a
