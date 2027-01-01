"""Opt-in M1 reel mechanics and preset current shaping. No plant reads in policy."""
from dataclasses import dataclass
import xml.etree.ElementTree as ET
import numpy as np
from .semantic_bowden import Housing, HousingTrace
from .semantic_cable_guard import CableGuard
from .reduced18_visual_policy import ramp


@dataclass(frozen=True)
class Reel(Housing):
    mm: float = 5.
    shape: str = "stock"
    rate: float = 1.
    thumb_rate: float = 1.
    trim_turns: float = 0.

    def mount(self,xml):
        root = ET.fromstring(super().mount(xml))
        for sign,suffix in [(1,"pull"),(-1,"return")]:
            source = root.find(f"./tendon/fixed[@name='in_index_flex_{suffix}']")
            dest = root.find(f"./tendon/fixed[@name='index_flex_{suffix}']")
            assert source[0].get("joint")=="index_flex"
            source[0].set("coef",str(sign*self.mm*.001))
            if self.rate!=1.:
                k = float(source.get("stiffness"))*self.rate
                for line,new in [(source,k),(dest,1/(1/k+1/self.housing_k))]:
                    preload = -float(line.get("stiffness"))*float(line.get("springlength").split()[1])
                    line.set("stiffness",str(new))
                    line.set("springlength",f"-1.5 {-preload/new}")
            if self.trim_turns:
                # Same measured displacement at both ferrules. No dynamic compensation.
                ks = [float(x.get("stiffness")) for x in (source,dest)]
                delta = .00075*self.trim_turns/sum(1/k for k in ks)
                for line,k in zip((source,dest),ks):
                    end = float(line.get("springlength").split()[1])
                    line.set("springlength",f"-1.5 {end-delta/k}")
        if self.thumb_rate!=1.:
            lines = [line for line in root.find("tendon") if line.get("name","").startswith("thumb_")]
            assert len(lines)==6
            for line in lines:
                line.set("stiffness",str(float(line.get("stiffness"))*self.thumb_rate))
                end = float(line.get("springlength").split()[1])
                line.set("springlength",f"-1.5 {end/self.thumb_rate}")
        return ET.tostring(root,encoding="unicode")


class ReelTrace(HousingTrace):
    def before(self,d):
        super().before(d)
        self.q1 = float(d.joint("index_flex").qpos[0])

    def sample(self,d):
        super().sample(d)
        self.position = getattr(self,"position",[])
        self.position.append(self.q1)

    def finish(self):
        out = super().finish()
        a = np.asarray(self.rows)
        mm = self.fixture.mm
        fields = dict(reaction_mNm=mm*(a[:,2]-a[:,3]),shaft_rad=np.array(self.position),
                      payout_mm=mm*np.array(self.position),speed_rad_s=a[:,-1],
                      payout_mm_s=mm*a[:,-1],current_A=a[:,-3],motor_mNm=60*a[:,-3],
                      distal_diff_N=a[:,6]-a[:,7],pull_N=a[:,2],return_N=a[:,3])
        peaks = {}
        for name,v in fields.items():
            i = int(abs(v).argmax())
            peaks[name] = dict(t_ms=i*.5,**{k:float(x[i]) for k,x in fields.items()})
        out.update(m1_peaks=peaks,above_40_5_ms=float(.5*np.sum(abs(fields["reaction_mNm"])>40.5)))
        return out


class ReelGuard(CableGuard):
    def __init__(self,mode,radius,calibrations,mm,shape):
        super().__init__(mode,radius,calibrations)
        self.gain = mm/5
        self.variant = shape
        self.shape = "trim25" if shape in ("align","spread","unload","lateral","stage","glide","soft11","soft7") else shape

    def prepare(self,t):
        a = super().prepare(t)
        if self.shape.startswith(("trim","stop")):
            # Inside prepare so the abort fade starts at the actual shaped command.
            depth = int(self.shape[4:])*.001
            for c in (self.task[1],self.task[4]):
                if c.midi in self.ready:
                    phase = t-c.on
                    a[0] -= depth*(ramp(phase,-.087,.036)-ramp(phase,-.046,.030))
        g = t-self.task[4].on
        bump = ramp(g,-.56,.11)-ramp(g,-.28,.15)
        if self.variant in ("align","unload"):
            a[11] -= .012*bump
        if self.variant=="spread":
            a[1] -= .008*bump
        if self.variant in ("lateral","stage","glide","soft11","soft7"):
            a[1] += .005*bump
        if self.variant in ("stage","glide","soft11","soft7"):
            # Redistribute the D4 approach before the downstroke.
            if 62 in self.ready:
                phase = t-self.task[1].on
                strength = {"stage":.030,"glide":.055,"soft11":.011,"soft7":.007}[self.variant]
                a[0] += strength*(ramp(phase,-.139,.033)-ramp(phase,-.102,.028))
                a[0] -= strength*(ramp(phase,-.100,.036)-ramp(phase,-.060,.033))
            if self.variant not in ("soft11","soft7") and 60 in self.ready:
                phase = t-self.task[0].on
                depth = .010 if self.variant=="stage" else .020
                a[10] -= depth*(ramp(phase,-.103,.038)-ramp(phase,-.052,.040))
        return a

    def command(self,ms):
        a = super().command(ms).copy()
        if self.shape=="smooth" and self.abort is None and 62 in self.ready:
            phase = ms*.001-self.task[1].on
            a[0] -= .050*(ramp(phase,-.089,.034)-ramp(phase,-.045,.042))
        if self.shape.startswith("ease") and self.abort is None:
            depth = int(self.shape[4:])*.001
            for c in (self.task[1],self.task[4]):
                if c.midi in self.ready:
                    phase = ms*.001-c.on
                    a[0] -= depth*(ramp(phase,-.091,.038)-ramp(phase,-.041,.041))
        if (self.shape=="stop25" and self.abort is not None
                and -.115<=self.abort-self.task[1].on<0):
            a[0] = self.last[0]+(self.retract[0]-self.last[0])*ramp(ms*.001,self.abort,.028)
        if self.variant=="unload" and self.abort is not None:
            if -.080<=self.abort-self.task[1].on<0:
                for j in (12,14,16):
                    a[j] = self.last[j]+(self.retract[j]-self.last[j])*ramp(ms*.001,self.abort,.022)
        if (self.variant=="soft7" and self.slow_index and self.abort is not None
                and -.115<=self.abort-self.task[1].on<-.061):
            # Reuse the existing 50 ms slow-index fade during earlier approach.
            a[0] = self.last[0]+(self.retract[0]-self.last[0])*ramp(ms*.001,self.abort,.050)
        a[0] *= self.gain
        return a
