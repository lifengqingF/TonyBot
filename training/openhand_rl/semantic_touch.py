"""Predeclared clocked current shaping after semantic strike permission."""
from .reduced18_visual_policy import ramp
from .semantic_stop import StagedStop
from .reduced18_octave_policy import FLEX

# thumb early and late mA, share on M10, percent unload on M9, G4 mA
CADENCE = {"follow":(0,0,0,0,14),"phase":(0,0,0,0,14),"tempo":(0,0,0,0,14),"mild":(12,16,.25,0,14)}
WAVES = dict(**CADENCE,pair=(40,55,.25,2,20),broad=(55,65,.46,0,20),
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


class Cadence(Touch):
    """Warp the attack phase only. No changes to the observation or score clock."""
    def __init__(self,*args):
        super().__init__(*args)
        self.sight = {}

    def observe_packet(self,packet):
        points = super().observe_packet(packet)
        if self.wave=="follow" and not self.visual.fault and "index" in points:
            v = packet.views[0]
            marker = v.features[0]
            if (v.capture_ms==3800 and marker.status=="visible" and marker.confidence>=.4
                    and 0<=packet.receipt_ms-v.capture_ms<=45):
                self.sight[3800] = (marker.center_px[0],marker.confidence,packet.receipt_ms)
        if self.visual.fault or "thumb" not in points:
            return points
        v = packet.views[0]
        f = v.features[4]
        if (v.capture_ms in (360,540) and f.status=="visible" and f.confidence>=.4
                and 0<=packet.receipt_ms-v.capture_ms<=45):
            self.sight[v.capture_ms] = (f.center_px[1],f.confidence,packet.receipt_ms)
        return points

    def lead_ms(self,note):
        if self.wave in ("phase","follow"):
            # Compensate for our own head start before estimating delayed descent.
            first = min(11.,max(0.,30*(self.sight.get(360,(-7.,))[0]+6.875)))
            if note==60:
                return first
            lag = 0.
            if 540 in self.sight:
                adjusted = self.sight[540][0]-.085*first
                lag = min(12.,max(0.,10*(2.0-adjusted)))
            return lag+{65:5,67:8}.get(note,0)
        if note==60:
            v = self.sight.get(360,(-7.,))[0]
            return (6 if self.wave=="mild" else 0)+min(10.,max(0.,20*(v+6.875)))
        v = self.sight.get(540,(1.,))[0]
        lag = min(12.,max(0.,10*(1.15-v)))
        return lag+{65:8 if self.wave=="mild" else 5,67:8}.get(note,0)

    def attack_clock(self,t):
        for c in self.task:
            u = t-c.on
            if c.midi in self.ready and -.18<u<.055:
                gain = ramp(u,-.18,.030)-ramp(u,.005,.050)
                return t+.001*gain*self.lead_ms(c.midi)
        return t


    def prepare(self,now):
        if self.abort is not None or self.visual.fault:
            return super().prepare(now)
        t = self.attack_clock(now)
        a = super().prepare(t)
        # Offset only the rising terms added by Octave.command after prepare.
        # The original release and clock checks remain on actual time.
        if t!=now:
            for c in self.task:
                u = now-c.on
                if c.midi not in self.ready or not -.18<u<.055:
                    continue
                def difference(start,width):
                    return ramp(t-c.on,start,width)-ramp(u,start,width)
                if c.name=="thumb":
                    advance = .014 if c.midi==60 else 0.
                    pulse = difference(-.117-advance,.09)
                    a[9] += .362*pulse
                    a[10] += .785*pulse
                    support = difference(-.069-advance,.067)
                else:
                    start = .126 if c.midi>=69 else .132
                    a[FLEX[c.name]] += .074*difference(-.19,.09)+.526*difference(-start,.11)
                    support = difference(-start+.075,.055)
                a[12] -= .45*support
                a[14] -= .32*support
                a[16] -= .15*support
        if self.wave=="follow" and self.abort is None and not self.visual.fault:
            # Only spread correction here. Raw readiness is checked independently.
            x = self.sight.get(3800,(2.,))[0]
            a[1] += min(.007,max(0.,.002*(2.-x)))*(ramp(t,3.85,.09)-ramp(t,4.06,.09))
        return a
