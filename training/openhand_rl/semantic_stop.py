"""Experimental terminal currents. Clock, existing semantic latch and previous requests only."""
from .semantic_settle import Settle
from .reduced18_visual_policy import ramp

STOPS = ("observe","stage1","stage2","fade50","fade60")


class StagedStop(Settle):
    def __init__(self,mode,radius,calibrations,mm,variant):
        super().__init__(mode,radius,calibrations,mm,"dfmix")
        self.stop_variant = variant

    def command(self,ms):
        a = super().command(ms)
        if self.abort is None or self.stop_variant=="observe":
            return a
        dt = ms*.001-self.abort
        c,f,g = (self.abort-self.task[j].on for j in (0,3,4))
        if self.stop_variant in ("stage2","fade50","fade60"):
            if 60 in self.ready and 0<=c<.085 and self.last[10]>.35:
                a[10] -= .035*ramp(dt,.040,.070)
            if 67 in self.ready:
                if -.060<=g<.052 and self.last[0]*self.gain>.445:
                    if self.stop_variant!="stage2" and -.045<=g<-.020:
                        width = .050 if self.stop_variant=="fade50" else .060
                        a[0] = self.gain*(self.last[0]+(self.retract[0]-self.last[0])*ramp(dt,0.,width))
                    a[0] -= .024*ramp(dt,.060,.090)
                elif .052<=g<.14:
                    # Finish the already scheduled release from the last
                    # request without issuing any new note commands.
                    for j,start,width in ((0,.052,.080),(12,.062,.065),
                                          (14,.062,.065),(16,.062,.065)):
                        base = self.retract[j]
                        remain = (1-ramp(g+dt,start,width))/max(1e-9,1-ramp(g-.001,start,width))
                        a[j] = (base+(self.last[j]-base)*remain)*(self.gain if j==0 else 1.)
            return a
        if 67 in self.ready and -.065<=g<.180:
            # Stage 1 follows the normal fade, stage 2 retains a small lift.
            a[0] -= .033*ramp(dt,.045,.075)
        if 60 in self.ready and 0<=c<.180:
            a[10] -= .035*ramp(dt,.040,.070)
        if 65 in self.ready and 0<=f<.155:
            # Same fixed thumb/support destinations as rollback2, also in hold.
            w = ramp(dt,0.,.050)
            for j,target in ((9,-.024),(10,-.180),(12,0.),(14,0.),(16,0.)):
                a[j] = self.last[j]+(target-self.last[j])*w
            for j,delta in ((8,-.031),(3,-.069),(1,-.017),(2,-.015)):
                a[j] = self.last[j]+delta*w
        return a
