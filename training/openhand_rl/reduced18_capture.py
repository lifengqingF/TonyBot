"""Capture-based thumb window and group alignment using only RGB centroids."""
from .reduced18_spread import SpreadPolicy
from .reduced18_visual_policy import ramp


class CapturePolicy(SpreadPolicy):
    capture_window = True

    def __init__(self,mode,beat,radius):
        super().__init__(mode,beat,radius)
        self.shift = 0.
        self.thumb = 0.

    def observe(self,ms,spots):
        super().observe(ms,spots)
        if self.visual.fault or not spots or self.beat!=1.:
            return
        # Inactive digits before the fan give a common lateral reference.
        # 20 ms camera cadence, E4 at 2550 (scale) or 550 (cross).
        if spots[0].capture==round(1000*self.e)+750:
            center = sum(self.visual.points[k][0] for k in ("middle","ring","little"))/3
            self.thumb = min(0.,max(-1.,center-10.4))
        if spots[0].capture==round(1000*self.e)+1510:
            center = sum(self.visual.points[k][0] for k in ("middle","ring","little"))/3
            self.shift = max(-3.,min(3.,center-41.8))

    def prepare(self,t):
        a = super().prepare(t)
        if self.beat==1.:
            u = t-self.e
            a[8] += .007*self.thumb*(ramp(u,.83,.12)-ramp(u,1.17,.10))
            a[3] -= .014*(ramp(u,1.06,.12)-ramp(u,1.27,.13))
            left = max(0.,-self.shift)
            a[11] += .006*self.shift*ramp(u,1.56,.15)
            a[1] += .0085*left*(ramp(u,1.70,.12)-ramp(u,2.12,.18))
            if self.task[-1].midi==72:
                a[7] += .007*(ramp(u,3.38,.17)-ramp(u,3.80,.16))
        return a


class ApproachPolicy(CapturePolicy):
    """Adjust thumb opposition on rightward offsets and delay G4 attack."""
    def observe(self,ms,spots):
        super().observe(ms,spots)
        if self.visual.fault or not spots:
            return
        if spots[0].capture==round(1000*self.e)+750:
            center = sum(self.visual.points[k][0] for k in ("middle","ring","little"))/3
            if center>12.:
                self.thumb = -.2*min(1.,(center-12.)*.6)

    def prepare(self,t):
        a = super().prepare(t)
        u = t-self.e
        a[1] -= .003*max(0.,self.shift)*(ramp(u,1.77,.12)-ramp(u,2.19,.13))
        if 67 in self.ready:
            v = t-self.e-2.
            a[0] += (.60-.074)*(ramp(v,-.128,.11)-ramp(v,-.132,.11))
            delta = ramp(v,-.053,.055)-ramp(v,-.057,.055)
            a[12] -= .45*delta
            a[14] -= .32*delta
            a[16] -= .15*delta
        return a
