"""M1 opt-in G4 approach. No measurement access beyond existing semantic policy."""
from .semantic_rollback import Rollback
from .reduced18_visual_policy import ramp


class Settle(Rollback):
    def __init__(self,mode,radius,calibrations,mm,profile):
        super().__init__(mode,radius,calibrations,mm)
        self.variant_name = "rollback2"
        self.profile = profile

    def prepare(self,t):
        a = super().prepare(t)
        if 67 in self.ready and self.abort is None:
            phase = t-self.task[4].on
            ease,fill = {"settle":(0.,0.),"ease":(.020,0.),"fill":(0.,.018),
                         "blend":(.015,.012)}[self.profile]
            a[0] -= ease*(ramp(phase,-.094,.026)-ramp(phase,-.058,.028))
            a[0] += fill*(ramp(phase,-.047,.030)-ramp(phase,-.009,.030))
        return a
