"""Predeclared clocked current shaping after semantic strike permission."""
from .reduced18_visual_policy import ramp
from .semantic_stop import StagedStop

# thumb early and late mA, share on M10, percent unload on M9, G4 mA
WAVES = dict(pair=(40,55,.25,2,20),broad=(55,65,.46,0,20),
             base=(0,0,0,0,0),soft=(30,36,.46,0,0),wide=(55,65,.46,0,0),
             share=(40,55,.25,2,0),index=(0,0,0,0,20),deep=(0,0,0,0,40))


def shape(a,t,ready,wave):
    early,late,flex,opp,index = WAVES[wave]
    for note,center in ((60,.466),(65,3.206)):
        if note not in ready:
            continue
        u = t-center
        start = ramp(u,-.060,.024)
        coast = ramp(u,-.034,.028)
        finish = ramp(u,.001,.028)
        delta = .001*(early*(start-coast)-late*(coast-finish))
        a[10] += delta
        a[9] += flex*delta
        a[8] *= 1-.01*opp*(start-finish)
    if 67 in ready:
        u = t-4.098
        a[0] += index*.001*(ramp(u,-.070,.030)-2*ramp(u,-.040,.032)+ramp(u,.003,.032))
    return a


class Touch(StagedStop):
    def prepare(self,t):
        a = super().prepare(t)
        if self.abort is not None or self.visual.fault:
            return a
        return shape(a,t,self.ready,self.wave)
