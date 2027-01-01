"""M1 opt-in G4 approach. No measurement access beyond existing semantic policy."""
from .semantic_rollback import Rollback
from .reduced18_visual_policy import ramp


# D4 approach and recovery mA before existing radius gain, F4 alignment mA.
PROFILES = {"df65":(24.,0.,6.),"dfmix":(24.,0.,6.),
            "dfshift":(24.,0.,6.),"dfboost":(24.,0.,6.),"dftime":(24.,0.,6.),
            "dfhold":(24.,0.,6.),"dfgentle":(21.,0.,6.),"dfearly":(25.,0.,6.),
            "df24":(24.,0.,6.),"df32":(32.,0.,6.),"df40":(40.,0.,6.),"df36":(36.,12.,6.),
            "dsoft":(12.,0.,0.),"dpush":(18.,9.,0.),
            "flead":(0.,0.,6.),"df":(12.,0.,6.),"dfpush":(18.,9.,6.)}


class Settle(Rollback):
    def __init__(self,mode,radius,calibrations,mm,profile):
        super().__init__(mode,radius,calibrations,mm)
        self.variant_name = "rollback2"
        self.profile = profile

    def prepare(self,t):
        a = super().prepare(t)
        if self.profile in PROFILES and self.abort is None:
            slow,restore,lead = PROFILES[self.profile]
            if 62 in self.ready:
                d = t-self.task[1].on
                finish = -.073 if self.profile=="dfearly" else -.064
                a[0] -= .001*slow*(ramp(d,-.096,.025)-ramp(d,finish,.023))
                if self.profile in ("dfshift","dftime","dfmix"):
                    # Advance only the gated D4 rise, hold release fixed.
                    lead_s = {"dfshift":.006,"dfmix":.003,"dftime":.010}[self.profile]
                    a[0] += .526*(ramp(d,-.132-lead_s,.11)-ramp(d,-.132,.11))
                if self.profile in ("dfhold","dfgentle","dfshift","dftime","dfboost","df65","dfmix"):
                    extra = {"dfgentle":.015,"dfboost":.054,"df65":.065,"dfmix":.060}.get(self.profile,.025)
                    a[0] += extra*(ramp(d,-.040,.019)-ramp(d,-.010,.030))
                a[0] += .001*restore*(ramp(d,-.055,.018)-ramp(d,-.030,.022))
            # Only advance the existing optically measured thumb-lag response.
            f = t-self.task[3].on
            a[8] -= .001*lead*self.lag*(ramp(f,-.26,.03)-ramp(f,-.17,.05))
        if 67 in self.ready and self.abort is None:
            phase = t-self.task[4].on
            ease,fill = {"settle":(0.,0.),"ease":(.020,0.),"fill":(0.,.018),
                         "blend":(.015,.012)}.get(self.profile,(.020,0.))
            a[0] -= ease*(ramp(phase,-.094,.026)-ramp(phase,-.058,.028))
            a[0] += fill*(ramp(phase,-.047,.030)-ramp(phase,-.009,.030))
        return a
