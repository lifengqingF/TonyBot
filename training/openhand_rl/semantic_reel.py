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
        self.shape = shape

    def prepare(self,t):
        a = super().prepare(t)
        if self.shape.startswith(("trim","stop")):
            # Inside prepare so the abort fade starts at the actual shaped command.
            depth = int(self.shape[4:])*.001
            for c in (self.task[1],self.task[4]):
                if c.midi in self.ready:
                    phase = t-c.on
                    a[0] -= depth*(ramp(phase,-.087,.036)-ramp(phase,-.046,.030))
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
        a[0] *= self.gain
        return a
