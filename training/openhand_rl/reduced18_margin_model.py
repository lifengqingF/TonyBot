"""H: physical yaw sector radius and cool current cap for the 18-motor rig."""
from dataclasses import replace
import xml.etree.ElementTree as ET
import numpy as np
from .piano import Piano,PianoKeyParams
from .reduced18_drive import Drive,KT,DT,P,R
from .reduced18_full import build
from .reduced18_visual_policy import ramp
from .reduced18_tempo_policy import Tempo,schedule as original_schedule

BASE_MM = 25
YAW = 11


def mount(xml,keys,cfg,radius,cap):
    root = ET.fromstring(build(xml,keys,**cfg))
    for motor in root.find("actuator"):
        motor.set("ctrlrange",f"{-cap} {cap}")
    for suffix,sign in [("pull",-1),("return",1)]:
        branch = root.find(f"./tendon/fixed[@name='shoulder_yaw_{suffix}']")
        route = branch.find("joint[@joint='yaw']")
        assert np.isclose(float(route.get("coef")),sign*.025)
        route.set("coef",str(sign*radius/1000))
    return ET.tostring(root,encoding="unicode")


def bench(seed,radius,cap,*,support=None):
    rng = np.random.default_rng(seed)
    cfg = dict(offset=rng.uniform(-.001,.001),gap=rng.uniform(.004,.005),
               stiffness=rng.uniform(1300,1500))
    down = rng.uniform(46,54)
    def assemble(xml,keys):
        rig = mount(xml,keys,cfg,radius,cap)
        return support(rig) if support else rig
    piano = Piano(55,72,PianoKeyParams(downweight_g=down),dt=DT,
                  augment_xml=assemble)
    piano.reset(0)
    return piano,dict(seed=seed,down=down,yaw_mm=radius,cap_A=cap,**cfg)


def schedule(mode,beat):
    if beat!=1000:
        return original_schedule(mode,beat)
    return tuple(replace(c,on=.55+j) for j,c in enumerate(original_schedule(mode,1200)))


class SectorPolicy(Tempo):
    capture_window = False

    def __init__(self,mode,beat,radius):
        super().__init__(mode,1200 if beat==1000 else beat)
        self.ratio = BASE_MM/radius
        if beat==1000:
            self.task = schedule(mode,beat)
            self.e = next(c.on for c in self.task if c.midi==64)
            self.first = self.e+.30
            self.beat = 1.

    def observe(self,ms,spots):
        previous = self.bias[65]
        super().observe(ms,spots)
        if self.beat==1.:
            if self.visual.fault or not spots:
                return
            stamp = spots[0].capture if self.capture_window else ms
            dt = self.e+self.beat-stamp*.001
            self.bias[65] = previous if dt>.34 else previous+.5*(self.bias[65]-previous)

    def prepare(self,t):
        a = super().prepare(t)
        if self.beat==1.:
            u = t-self.e
            a[YAW] = -10.7*(.028*ramp(u,.14,.24)+.037*ramp(u,1.14,.24))
            a[YAW] -= -.015*(ramp(u,.15,.15)-ramp(u,.50,.26))
            a[YAW] -= .115*(ramp(u,1.15,.15)-ramp(u,1.55,.28))
        a[YAW] *= self.ratio
        return a


class LimitedDrive(Drive):
    """Measure actual current every step. The policy never receives this trace."""
    def __init__(self,m,d,radius,cap):
        super().__init__(m,d)
        self.radius = radius/1000
        self.cap = cap
        self.axis_caps = np.full(m.nu,float(cap))
        self.log = []
        self.windows = []
        self.limited = 0
        self.start = None
        self.step = 0

    def apply(self,request):
        # Keep bus/back-EMF and temperature constraints. Cold cap is independent.
        bound = self.axis_caps*np.clip((P["cutoff_C"]-self.temp) /
                                (P["cutoff_C"]-P["derate_C"]),0.,1.)
        super().apply(np.clip(request,-bound,bound))
        if np.any(abs(self.d.ctrl)>bound+1e-9):
            raise ValueError("infeasible current/voltage envelope")
        actual = float(self.d.ctrl[YAW])
        margin = float(self.axis_caps[YAW])-abs(actual)
        if abs(request[YAW]-actual)>1e-9:
            self.limited += 1
        if margin<.1*self.cap:
            if self.start is None:
                self.start = self.step
                self.windows.append([self.step*DT,self.step*DT])
            self.windows[-1][1] = (self.step+1)*DT
        else:
            self.start = None
        if self.step%20==0:
            self.log.append([self.step//2,*[round(float(v),7) for v in (
                request[YAW],actual,margin,margin*KT*self.radius/R,
                self.d.qpos[self.q[YAW]],self.d.qvel[self.v[YAW]])]])
        self.step += 1

    def summary(self):
        peak = max(abs(z[2]) for z in self.log)
        return dict(sample_ms=10,trace=self.log,near_limit_s=self.windows,
                    limited_steps=self.limited,sampled_peak_A=peak,
                    sampled_peak_times_ms=[z[0] for z in self.log if abs(z[2])==peak])
