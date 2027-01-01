"""Passive hardware alternatives. All parameters in SI. No feedback."""
from dataclasses import dataclass
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from .reduced18_drive import MOTORS,DT
from .reduced18_nine_screen import FIXTURES


@dataclass(frozen=True)
class Hardware:
    base: str
    pad_k: float = 800.
    pad_c: float = 3.
    extra_b: float = 0.
    inertia: float = 0.
    friction: float = 0.

    @property
    def yaw(self):
        return FIXTURES[self.base].yaw

    def mount(self,xml):
        root = ET.fromstring(FIXTURES[self.base].mount(xml))
        for name in ("index","thumb"):
            j = root.find(f".//joint[@name='{name}_compression']")
            j.set("stiffness",str(self.pad_k))
            j.set("damping",str(self.pad_c))
        if self.extra_b:
            for i in (0,9,10):
                body = root.find(f".//body[@name='{MOTORS[i]}']")
                j = body.find("joint")
                j.set("damping",str(float(j.get("damping"))+self.extra_b))
                j.set("frictionloss",str(self.friction))
                j.set("armature",str(self.inertia))
        return ET.tostring(root,encoding="unicode")


def hardware(base,design):
    if design not in DESIGNS:
        from .semantic_mass import Mass,VARIANTS
        return Mass(base,**VARIANTS[design])
    return Hardware(base,**DESIGNS[design])


DESIGNS = dict(stock={},dashpot=dict(pad_c=6.),firm=dict(pad_k=950.,pad_c=5.),
               rotor=dict(extra_b=.00003,inertia=2.e-7,friction=.00010),
               soft=dict(pad_k=700.,pad_c=5.))


class Meter:
    """Evaluator energy ledger, sampled at the beginning of each integration step."""
    def __init__(self,m,name):
        axes = [MOTORS[i] for i in ((9,10) if name=="thumb" else (0,))]
        ids = [m.joint(x).dofadr[0] for x in axes+[name+"_compression"]]
        self.v = np.array(ids)
        self.damping = m.dof_damping[self.v]
        self.inertia = np.array([m.body(x).inertia[2] for x in axes])+m.dof_armature[self.v[:-1]]
        self.mass = m.body(name+"_cushion").mass[0]
        self.heat = np.zeros(len(ids))
        self.peak = np.zeros(len(ids))
        self.friction = 0.
        self.prev = None

    def sample(self,d):
        speed = d.qvel[self.v]
        self.heat += self.damping*speed**2*(1000*DT)
        self.peak = np.maximum(self.peak,abs(speed))
        self.prev = speed

    def finish_step(self,d):
        # Scalar friction-loss constraints report solver forces on named DOFs.
        for j in range(d.nefc):
            if d.efc_type[j]==mj.mjtConstraint.mjCNSTR_FRICTION_DOF and d.efc_id[j] in self.v[:-1]:
                i = int(np.argmax(self.v==d.efc_id[j]))
                self.friction -= d.efc_force[j]*self.prev[i]*(1000*DT)

    def read(self):
        return dict(viscous_mJ=self.heat.tolist(),rotor_friction_mJ=float(self.friction),
                    peak_abs_speed=self.peak.tolist(),rotor_inertia=self.inertia.tolist(),
                    rotor_peak_mJ=(500*self.inertia*self.peak[:-1]**2).tolist(),
                    relative_pad_peak_mJ=float(500*self.mass*self.peak[-1]**2))
